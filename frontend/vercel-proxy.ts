import { Buffer } from "node:buffer";
import { createHash, timingSafeEqual } from "node:crypto";
import { env } from "node:process";
import { next } from "@vercel/functions";

const privateHeaders = {
  "Cache-Control": "private, no-store",
  "Vercel-CDN-Cache-Control": "no-store",
};

function digest(value: string) {
  return createHash("sha256").update(value).digest();
}

export default function protectAuctionScout(request: Request): Response {
  const url = new URL(request.url);
  if (
    url.pathname === "/api/ebay/account-deletion" &&
    (request.method === "GET" || request.method === "POST")
  ) {
    return next({ headers: privateHeaders });
  }

  const password = env.AUCTIONSCOUT_PASSWORD;
  if (!password || !/^[!-~]{20,}$/.test(password)) {
    console.error("Set AUCTIONSCOUT_PASSWORD to at least 20 printable ASCII characters without spaces.");
    return new Response("AuctionScout access is not configured.", {
      status: 503,
      headers: privateHeaders,
    });
  }

  const credentials = request.headers.get("authorization")?.match(/^Basic +(\S+)$/i)?.[1];
  const expected = Buffer.from(`auctionscout:${password}`, "utf8").toString("base64");
  if (!credentials || !timingSafeEqual(digest(credentials), digest(expected))) {
    return new Response("Sign in with the username auctionscout and your AuctionScout password.", {
      status: 401,
      headers: {
        ...privateHeaders,
        "WWW-Authenticate": 'Basic realm="AuctionScout", charset="UTF-8"',
      },
    });
  }

  if (!["GET", "HEAD", "OPTIONS"].includes(request.method)) {
    const origin = request.headers.get("origin");
    const fetchSite = request.headers.get("sec-fetch-site");
    if (
      (origin !== null && origin !== url.origin) ||
      fetchSite === "cross-site" ||
      fetchSite === "same-site"
    ) {
      return new Response("Cross-origin changes are not allowed.", {
        status: 403,
        headers: privateHeaders,
      });
    }
  }

  const headers = new Headers(request.headers);
  headers.delete("authorization");
  return next({ request: { headers }, headers: privateHeaders });
}
