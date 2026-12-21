import { Buffer } from "node:buffer";
import { createHash, createPublicKey, verify, type KeyObject } from "node:crypto";
import { env } from "node:process";
import { put } from "@vercel/blob";

const endpoint = new URL("https://auction-scout.vercel.app/api/ebay/account-deletion");
const ebayApi = "https://api.ebay.com";
const noStore = { "Cache-Control": "no-store" };
const base64Pattern = /^[A-Za-z0-9+/]+={0,2}$/;
const supportedDigests = new Set(["sha1", "sha256"]);

type JsonObject = Record<string, unknown>;
type DeletionNotice = {
  notificationId: string;
  eventDate: string;
  userId?: string;
  username?: string;
};
type SigningKey = { key: KeyObject; digest: string; expiresAt: number };

function asObject(value: unknown): JsonObject | undefined {
  return value !== null && typeof value === "object" && !Array.isArray(value)
    ? (value as JsonObject)
    : undefined;
}

function parseObject(json: string): JsonObject | undefined {
  try {
    return asObject(JSON.parse(json));
  } catch (error) {
    if (error instanceof SyntaxError) return undefined;
    throw error;
  }
}

function readNotice(body: Buffer): DeletionNotice | undefined {
  const payload = parseObject(body.toString("utf8"));
  if (asObject(payload?.metadata)?.topic !== "MARKETPLACE_ACCOUNT_DELETION") return;
  const notification = asObject(payload?.notification);
  const data = asObject(notification?.data);
  const notificationId = notification?.notificationId;
  const eventDate = notification?.eventDate;
  const userId = typeof data?.userId === "string" && data.userId.trim() ? data.userId : undefined;
  const username = typeof data?.username === "string" && data.username.trim() ? data.username : undefined;
  if (
    typeof notificationId !== "string" ||
    !/^[A-Za-z0-9_-]{1,128}$/.test(notificationId) ||
    typeof eventDate !== "string" ||
    !Number.isFinite(Date.parse(eventDate)) ||
    (!userId && !username)
  ) return;

  return { notificationId, eventDate, userId, username };
}

export function createWebhookHandler(enqueue: (notice: DeletionNotice) => Promise<void>) {
  const keys = new Map<string, SigningKey>();
  let accessToken: { value: string; expiresAt: number } | undefined;

  async function applicationToken(appId: string, certId: string): Promise<string> {
    if (accessToken && accessToken.expiresAt > Date.now()) return accessToken.value;
    const response = await fetch(`${ebayApi}/identity/v1/oauth2/token`, {
      method: "POST",
      redirect: "error",
      signal: AbortSignal.timeout(5000),
      headers: {
        Authorization: `Basic ${Buffer.from(`${appId}:${certId}`).toString("base64")}`,
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: new URLSearchParams({
        grant_type: "client_credentials",
        scope: `${ebayApi}/oauth/api_scope`,
      }),
    });
    if (!response.ok) throw new Error(`eBay token request failed (${response.status})`);
    const data = asObject(await response.json());
    if (typeof data?.access_token !== "string" || !data.access_token ||
        typeof data.expires_in !== "number" || !Number.isFinite(data.expires_in) || data.expires_in <= 0) {
      throw new Error("eBay returned an invalid token response");
    }
    accessToken = { value: data.access_token, expiresAt: Date.now() + (data.expires_in - 60) * 1000 };
    return accessToken.value;
  }

  async function signingKey(kid: string, appId: string, certId: string): Promise<SigningKey | undefined> {
    const cached = keys.get(kid);
    if (cached && cached.expiresAt > Date.now()) return cached;
    const token = await applicationToken(appId, certId);
    const response = await fetch(`${ebayApi}/commerce/notification/v1/public_key/${kid}`, {
      redirect: "error",
      signal: AbortSignal.timeout(5000),
      headers: { Authorization: `Bearer ${token}` },
    });
    if (response.status === 404) return undefined;
    if (!response.ok) throw new Error(`eBay public key request failed (${response.status})`);
    const data = asObject(await response.json());
    const digest = typeof data?.digest === "string" ? data.digest.toLowerCase() : "";
    if (
      typeof data?.key !== "string" ||
      typeof data.algorithm !== "string" ||
      data.algorithm.toLowerCase() !== "ecdsa" ||
      !supportedDigests.has(digest)
    ) throw new Error("eBay returned an unsupported notification signing key");
    // eBay may return the PEM without line breaks after and before its delimiters.
    const key = createPublicKey(data.key.replace("-----BEGIN PUBLIC KEY-----", "$&\n")
      .replace("-----END PUBLIC KEY-----", "\n$&"));
    if (key.asymmetricKeyType !== "ec") throw new Error("eBay returned a non-EC notification signing key");
    const entry = { key, digest, expiresAt: Date.now() + 60 * 60 * 1000 };
    if (keys.size >= 32) {
      const oldest = keys.keys().next();
      if (!oldest.done) keys.delete(oldest.value);
    }
    keys.set(kid, entry);
    return entry;
  }

  const reply = (status: number, error: string) => Response.json({ error }, { status, headers: noStore });

  return async function handleWebhook(request: Request): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname !== endpoint.pathname) return reply(404, "Not found");
    if (request.method !== "GET" && request.method !== "POST") {
      return new Response(null, { status: 405, headers: { ...noStore, Allow: "GET, POST" } });
    }

    const token = env.EBAY_DELETION_VERIFICATION_TOKEN;
    if (!token || !/^[A-Za-z0-9_-]{32,80}$/.test(token)) {
      console.error("eBay webhook requires a valid EBAY_DELETION_VERIFICATION_TOKEN");
      return reply(503, "Webhook is not configured");
    }
    if (request.method === "GET") {
      const challenge = url.searchParams.get("challenge_code");
      if (!challenge || challenge.length > 512) return reply(400, "Invalid challenge_code");
      const challengeResponse = createHash("sha256").update(challenge).update(token).update(endpoint.href).digest("hex");
      return Response.json({ challengeResponse }, { headers: noStore });
    }

    const header = request.headers.get("x-ebay-signature");
    if (!header || header.length > 2048 || !base64Pattern.test(header)) return reply(412, "Invalid signature");
    const envelope = parseObject(Buffer.from(header, "base64").toString("utf8"));
    const kid = envelope?.kid;
    const signature = envelope?.signature;
    const digest = typeof envelope?.digest === "string" ? envelope.digest.toLowerCase() : "";
    if (
      typeof kid !== "string" || !/^[A-Za-z0-9_-]{1,128}$/.test(kid) ||
      typeof signature !== "string" || !base64Pattern.test(signature) ||
      typeof envelope?.alg !== "string" || envelope.alg.toLowerCase() !== "ecdsa" ||
      !supportedDigests.has(digest)
    ) return reply(412, "Invalid signature");

    const body = Buffer.from(await request.arrayBuffer());
    if (body.length > 64 * 1024) return reply(413, "Notification is too large");
    const notice = readNotice(body);
    if (!notice) return reply(400, "Invalid account deletion notification");
    const { EBAY_APP_ID: appId, EBAY_CERT_ID: certId } = env;
    if (!appId || !certId) {
      console.error("eBay webhook requires production EBAY_APP_ID and EBAY_CERT_ID to verify notifications");
      return reply(503, "Webhook is not configured");
    }

    let entry: SigningKey | undefined;
    try {
      entry = await signingKey(kid, appId, certId);
    } catch {
      console.error("eBay account deletion: could not fetch the notification signing key");
      return reply(503, "Notification verification unavailable");
    }
    if (!entry || entry.digest !== digest || !verify(digest, body, entry.key, Buffer.from(signature, "base64"))) {
      return reply(412, "Invalid signature");
    }

    try {
      await enqueue(notice);
    } catch {
      console.error("eBay account deletion: could not write to the private review queue");
      return reply(503, "Notification storage unavailable");
    }
    return new Response(null, { status: 204, headers: noStore });
  };
}

export default {
  fetch: createWebhookHandler(async (notice) => {
    await put(`ebay-account-deletion/${notice.notificationId}.json`, JSON.stringify(notice), {
      access: "private",
      contentType: "application/json",
      addRandomSuffix: false,
      allowOverwrite: true,
      abortSignal: AbortSignal.timeout(5000),
    });
  }),
};
