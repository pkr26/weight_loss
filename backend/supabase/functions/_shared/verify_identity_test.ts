import { SignJWT } from "jose";
import {
  type IdentityVerificationConfiguration,
  InvalidIdentityTokenError,
  verifyIdentity,
} from "./verify_identity.ts";

const NOW = 1_900_000_000;
const ISSUER = "https://auth.synthetic.invalid/auth/v1";
const AUDIENCE = "authenticated";
const SUBJECT = "00000000-0000-7000-8000-000000000001";
const SESSION = "00000000-0000-8000-8000-000000000002";
const CANARY = "SECRET_CANARY_IDENTITY_TOKEN";
const pair = await crypto.subtle.generateKey(
  { name: "ECDSA", namedCurve: "P-256" },
  false,
  ["sign", "verify"],
);
const other = await crypto.subtle.generateKey(
  { name: "ECDSA", namedCurve: "P-256" },
  false,
  ["sign", "verify"],
);
const config: IdentityVerificationConfiguration = {
  publicKey: pair.publicKey,
  issuer: ISSUER,
  audience: AUDIENCE,
  now: new Date(NOW * 1000),
};
const claims = {
  iss: ISSUER,
  aud: AUDIENCE,
  sub: SUBJECT,
  session_id: SESSION,
  exp: NOW + 60,
  iat: NOW,
  nbf: NOW,
};
function assert(
  condition: unknown,
  message = "assertion failed",
): asserts condition {
  if (!condition) throw new Error(message);
}
async function token(value: Record<string, unknown> = claims): Promise<string> {
  return await new SignJWT(value).setProtectedHeader({
    alg: "ES256",
    typ: "JWT",
    kid: "synthetic-key",
  }).sign(pair.privateKey);
}
function b64(data: Uint8Array): string {
  return btoa(String.fromCharCode(...data)).replaceAll("+", "-").replaceAll(
    "/",
    "_",
  ).replace(/=+$/, "");
}
async function signedRaw(header: string, payload: string): Promise<string> {
  const enc = new TextEncoder();
  const data = `${b64(enc.encode(header))}.${b64(enc.encode(payload))}`;
  const signature = await crypto.subtle.sign(
    { name: "ECDSA", hash: "SHA-256" },
    pair.privateKey,
    enc.encode(data),
  );
  return `${data}.${b64(new Uint8Array(signature))}`;
}
async function rejects(value: string, cfg = config): Promise<void> {
  try {
    await verifyIdentity(value, cfg);
    throw new Error("invalid token was accepted");
  } catch (error) {
    assert(error instanceof InvalidIdentityTokenError, "unexpected error type");
    assert(error.message === "Invalid identity token.");
    assert(
      !String(error).includes(CANARY) && !error.stack?.includes(CANARY),
      "sensitive error leak",
    );
    assert(!("cause" in error), "underlying error cause leaked");
  }
}
Deno.test("valid synthetic identity is minimal, immutable, and audience arrays work", async () => {
  const verified = await verifyIdentity(await token(), config);
  assert(
    verified.subject === SUBJECT && verified.sessionId === SESSION &&
      Object.isFrozen(verified),
  );
  assert(Object.keys(verified).sort().join(",") === "sessionId,subject");
  assert(
    (await verifyIdentity(
      await token({ ...claims, aud: ["other", AUDIENCE] }),
      config,
    )).subject === SUBJECT,
  );
});
Deno.test("wrong key, signature, algorithm, type, or protected header is rejected", async () => {
  const good = await token();
  await rejects(good, { ...config, publicKey: other.publicKey });
  await rejects(good, { ...config, publicKey: pair.privateKey });
  await rejects(good, { ...config, now: new Date(Number.NaN) });
  await rejects(good, { ...config, issuer: "" });
  const hs = await crypto.subtle.importKey(
    "raw",
    new Uint8Array(32),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["verify"],
  );
  await rejects(good, { ...config, publicKey: hs });
  const parts = good.split(".");
  parts[2] = (parts[2][0] === "A" ? "B" : "A") + parts[2].slice(1);
  await rejects(parts.join("."));
  const canonical = good.split(".");
  const alphabet =
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  const index = alphabet.indexOf(canonical[2].at(-1)!);
  canonical[2] = canonical[2].slice(0, -1) +
    alphabet[(index & 48) | ((index + 1) & 15)];
  await rejects(canonical.join("."));
  for (
    const header of [
      '{"alg":"HS256","typ":"JWT"}',
      '{"alg":"none","typ":"JWT"}',
      '{"alg":"ES256"}',
      '{"alg":"ES256","typ":"other"}',
      '{"alg":"ES256","typ":"JWT","crit":["b64"],"b64":false}',
      '{"alg":"ES256","typ":"JWT","jku":"https://synthetic.invalid"}',
      '{"alg":"ES256","typ":"JWT","alg":"ES256"}',
      '{"alg":"ES256","typ":"JWT","\\u0061lg":"ES256"}',
    ]
  ) await rejects(await signedRaw(header, JSON.stringify(claims)));
});
Deno.test("issuer, audience, UUID identity and required claims fail closed", async () => {
  for (
    const altered of [
      { ...claims, iss: "https://wrong.invalid" },
      { ...claims, aud: "other" },
      { ...claims, aud: [AUDIENCE, false] },
      { ...claims, aud: [] },
      { ...claims, sub: "" },
      { ...claims, sub: "ABCDEF12-0000-7000-8000-000000000001" },
      { ...claims, sub: SUBJECT + "x" },
      { ...claims, session_id: "not-a-uuid" },
      { ...claims, exp: undefined },
      { ...claims, sub: undefined },
      { ...claims, session_id: undefined },
      { ...claims, iss: undefined },
      { ...claims, aud: undefined },
    ]
  ) await rejects(await token(altered));
});
Deno.test("expiration, not-before and issued-at reject bad or ambiguous numbers", async () => {
  for (
    const altered of [
      { ...claims, exp: NOW },
      { ...claims, exp: NOW - 1 },
      { ...claims, nbf: NOW + 1 },
      { ...claims, iat: NOW + 1 },
      { ...claims, exp: true },
      { ...claims, exp: "1900000060" },
      { ...claims, exp: 253_402_300_800 },
      { ...claims, nbf: null },
      { ...claims, iat: -1 },
    ]
  ) await rejects(await token(altered));
  for (
    const n of [
      "1900000060.0",
      "1.9e9",
      "1e309",
      "9999999999999999999999999999",
    ]
  ) {
    const payload = JSON.stringify(claims).replace(String(NOW + 60), n);
    await rejects(await signedRaw('{"alg":"ES256","typ":"JWT"}', payload));
  }
});
Deno.test("duplicates at every depth, malformed encodings and errors never disclose canaries", async () => {
  const header = '{"alg":"ES256","typ":"JWT"}';
  const good = JSON.stringify(claims);
  for (
    const payload of [
      good.replace('"sub":', `"sub":"${SUBJECT}","sub":`),
      good.replace('"sub":', `"sub":"${SUBJECT}","\\u0073ub":`),
      good.replace(/}$/, ',"extra":{"a":1,"\\u0061":2}}'),
      good.replace('"session_id":', `"session_id":"${CANARY}","session_id":`),
      '{"sub":"unterminated}',
    ]
  ) await rejects(await signedRaw(header, payload));
  for (
    const bad of [
      CANARY,
      `${CANARY}..`,
      "a.b.c.d",
      "a.b.===",
      "x".repeat(16 * 1024 + 1),
    ]
  ) await rejects(bad);
  await rejects(await token({ ...claims, sub: CANARY }));
});
