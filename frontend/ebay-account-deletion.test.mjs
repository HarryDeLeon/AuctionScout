import assert from "node:assert/strict";
import { Buffer } from "node:buffer";
import { generateKeyPairSync, sign } from "node:crypto";
import { once } from "node:events";
import { createServer } from "node:http";
import { env } from "node:process";
import { beforeEach, test } from "node:test";
import webhook, { createWebhookHandler } from "./ebay-account-deletion.ts";

const endpoint = "https://auction-scout.vercel.app/api/ebay/account-deletion";
const verificationToken = "test-only-webhook-token-000000000";
const originalEnv = Object.fromEntries(
  ["EBAY_DELETION_VERIFICATION_TOKEN", "EBAY_APP_ID", "EBAY_CERT_ID", "BLOB_READ_WRITE_TOKEN", "VERCEL_BLOB_API_URL"]
    .map((name) => [name, env[name]]),
);

beforeEach((t) => {
  env.EBAY_DELETION_VERIFICATION_TOKEN = verificationToken;
  env.EBAY_APP_ID = "fixture-app-id";
  env.EBAY_CERT_ID = "fixture-cert-id";
  t.after(() => {
    for (const [name, value] of Object.entries(originalEnv)) {
      if (value === undefined) delete env[name];
      else env[name] = value;
    }
  });
});

function signedNotice() {
  const { publicKey, privateKey } = generateKeyPairSync("ec", { namedCurve: "prime256v1" });
  const body = JSON.stringify({
    metadata: { topic: "MARKETPLACE_ACCOUNT_DELETION" },
    notification: {
      notificationId: "fixture-notice",
      eventDate: "2026-01-01T00:00:00Z",
      data: { userId: "fixture-user", eiasToken: "unneeded-fixture-field" },
    },
  }, null, 2);
  const signature = sign("sha1", Buffer.from(body), privateKey).toString("base64");
  const header = Buffer.from(JSON.stringify({ alg: "ecdsa", kid: "fixture-key", signature, digest: "SHA1" }))
    .toString("base64");
  const key = publicKey.export({ format: "pem", type: "spki" }).replaceAll("\n", "");
  return { body, header, key };
}

function fakeEbay(t, key) {
  return t.mock.method(globalThis, "fetch", async (url, options) => {
    if (url === "https://api.ebay.com/identity/v1/oauth2/token") {
      assert.equal(options.body.get("grant_type"), "client_credentials");
      assert.equal(options.body.get("scope"), "https://api.ebay.com/oauth/api_scope");
      return Response.json({ access_token: "fixture-access-token", expires_in: 7200 });
    }
    assert.equal(url, "https://api.ebay.com/commerce/notification/v1/public_key/fixture-key");
    assert.equal(options.headers.Authorization, "Bearer fixture-access-token");
    return Response.json({ key, algorithm: "ECDSA", digest: "SHA1" });
  });
}

test("answers the validation challenge using the exact registered URL and token", async () => {
  delete env.EBAY_APP_ID;
  delete env.EBAY_CERT_ID;
  const handler = createWebhookHandler(() => assert.fail("challenge must not queue a notice"));
  const response = await handler(new Request(`${endpoint}?challenge_code=probe`));
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), {
    challengeResponse: "5cea5d4665b5787b3a29290637118c5b0ac2fd05b99161081c3ca2b0a1ecfccb",
  });
  assert.equal(response.headers.get("cache-control"), "no-store");
  assert.equal((await handler(new Request(endpoint))).status, 400);
});

test("queues a verified notice before acknowledging, retaining only review fields", async (t) => {
  const { body, header, key } = signedNotice();
  env.BLOB_READ_WRITE_TOKEN = "vercel_blob_rw_fixture_token";
  const queue = [];
  const blob = createServer(async (request, response) => {
    const pathname = new URL(request.url, "http://127.0.0.1").searchParams.get("pathname");
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    queue.push({
      pathname, method: request.method, access: request.headers["x-vercel-blob-access"],
      data: JSON.parse(Buffer.concat(chunks).toString()),
    });
    response.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify({ pathname }));
  });
  blob.listen(0, "127.0.0.1");
  await once(blob, "listening");
  t.after(() => new Promise((resolve) => blob.close(resolve)));
  env.VERCEL_BLOB_API_URL = `http://127.0.0.1:${blob.address().port}`;
  const fetch = fakeEbay(t, key);
  const post = (value) => new Request(endpoint, {
    method: "POST", body: value, headers: { "x-ebay-signature": header },
  });

  assert.equal((await webhook.fetch(post(body))).status, 204);
  assert.deepEqual(queue, [{
    pathname: "ebay-account-deletion/fixture-notice.json", method: "PUT", access: "private",
    data: { notificationId: "fixture-notice", eventDate: "2026-01-01T00:00:00Z", userId: "fixture-user" },
  }]);
  assert.equal((await webhook.fetch(post(body.replace("fixture-user", "different-user")))).status, 412);
  assert.equal(queue.length, 1);
  assert.equal(fetch.mock.callCount(), 2);
});

test("rejects unsigned notices and does not acknowledge failed queue writes", async (t) => {
  const { body, header, key } = signedNotice();
  const fetch = fakeEbay(t, key);
  const log = t.mock.method(console, "error", () => {});
  const handler = createWebhookHandler(async () => { throw new Error("fixture write failure"); });

  assert.equal((await handler(new Request(endpoint, { method: "POST", body }))).status, 412);
  assert.equal(fetch.mock.callCount(), 0);
  assert.equal((await handler(new Request(endpoint, {
    method: "POST", body, headers: { "x-ebay-signature": header },
  }))).status, 503);
  assert.equal(log.mock.callCount(), 1);
});
