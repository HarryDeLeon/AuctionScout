import assert from "node:assert/strict";
import { Buffer } from "node:buffer";
import { env } from "node:process";
import { afterEach, beforeEach, test } from "node:test";
import protectAuctionScout from "./vercel-proxy.ts";

const password = "fixture-only-password-0123";
const originalPassword = env.AUCTIONSCOUT_PASSWORD;
const baseUrl = "https://auction.example";
const basic = (value) => `Basic ${Buffer.from(value).toString("base64")}`;
const authorization = basic(`auctionscout:${password}`);

beforeEach(() => {
  env.AUCTIONSCOUT_PASSWORD = password;
});

afterEach(() => {
  if (originalPassword === undefined) delete env.AUCTIONSCOUT_PASSWORD;
  else env.AUCTIONSCOUT_PASSWORD = originalPassword;
});

test("challenges unauthenticated requests to the dashboard, assets, API and SSE", () => {
  for (const path of ["/", "/assets/app.js", "/api/searches", "/api/events/1"]) {
    const response = protectAuctionScout(new Request(baseUrl + path));
    assert.equal(response.status, 401, path);
    assert.match(response.headers.get("www-authenticate"), /^Basic realm="AuctionScout"/);
    assert.match(response.headers.get("cache-control"), /no-store/);
  }
  for (const value of [basic(`other:${password}`), basic("auctionscout:wrong"), `Bearer ${authorization}`]) {
    const response = protectAuctionScout(new Request(baseUrl, { headers: { authorization: value } }));
    assert.equal(response.status, 401);
  }
});

test("fails closed if the server password is missing or too short", (t) => {
  t.mock.method(console, "error", () => {});
  for (const value of [undefined, "too-short"]) {
    if (value === undefined) delete env.AUCTIONSCOUT_PASSWORD;
    else env.AUCTIONSCOUT_PASSWORD = value;
    const response = protectAuctionScout(new Request(baseUrl, { headers: { authorization } }));
    assert.equal(response.status, 503);
    assert.equal(response.headers.has("x-middleware-next"), false);
  }
});

test("forwards same-origin changes and live events without forwarding credentials", () => {
  for (const [path, init] of [
    ["/", { headers: {} }],
    ["/api/searches", { method: "POST", headers: { origin: baseUrl } }],
    ["/api/events/1", { headers: { accept: "text/event-stream" } }],
  ]) {
    const response = protectAuctionScout(new Request(baseUrl + path, {
      ...init,
      headers: { ...init.headers, authorization },
    }));
    assert.equal(response.headers.get("x-middleware-next"), "1");
    assert.equal(response.headers.has("x-middleware-request-authorization"), false);
    if (init.headers.accept) {
      assert.equal(response.headers.get("x-middleware-request-accept"), init.headers.accept);
    }
    assert.match(response.headers.get("cache-control"), /private, no-store/);
  }
});

test("rejects cross-origin changes even with valid browser credentials", () => {
  for (const headers of [{ origin: "https://other.example" }, { "sec-fetch-site": "same-site" }]) {
    const response = protectAuctionScout(new Request(baseUrl + "/api/searches/1", {
      method: "DELETE",
      headers: { ...headers, authorization },
    }));
    assert.equal(response.status, 403);
  }
});

test("only GET and POST on the exact eBay notification path bypass password protection", () => {
  const path = "/api/ebay/account-deletion";
  for (const method of ["GET", "POST"]) {
    const response = protectAuctionScout(new Request(`${baseUrl}${path}?challenge_code=example`, { method }));
    assert.equal(response.headers.get("x-middleware-next"), "1");
  }
  for (const [target, method] of [[path, "DELETE"], [`${path}/`, "GET"], [`${path}/review`, "GET"]]) {
    const response = protectAuctionScout(new Request(baseUrl + target, { method }));
    assert.equal(response.status, 401);
  }
});
