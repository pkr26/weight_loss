import { CompactSign, SignJWT } from "jose";
import {
  authenticateRequest,
  RequestAuthenticationDenied,
} from "./tree/backend/supabase/functions/_shared/authenticate_request.ts";
import type { SessionStatusCheckEvidence } from "./tree/backend/supabase/functions/_shared/session_status.ts";
import type { VerifiedIdentity } from "./tree/backend/supabase/functions/_shared/verify_identity.ts";

const EXPIRY = 2_000_000_123_000;
const START = EXPIRY - 2_500;
const BODY = "SYNTHETIC_INDEPENDENT_BODY";
const CANARY = "SYNTHETIC_INDEPENDENT_REPOSITORY_CAUSE";
const SUBJECT = "00000000-0000-4000-8000-000000000010";
const SESSION = "00000000-0000-4000-8000-000000000011";
const keys = await crypto.subtle.generateKey(
  { name: "ECDSA", namedCurve: "P-256" },
  false,
  ["sign", "verify"],
);
const config = {
  publicKey: keys.publicKey,
  issuer: "https://independent.invalid",
  audience: "fixture-identity",
};
const claims = {
  sub: SUBJECT,
  session_id: SESSION,
  iss: config.issuer,
  aud: config.audience,
  exp: EXPIRY / 1_000,
};
const facts = {
  subject: SUBJECT,
  sessionId: SESSION,
  accountStatus: "active",
  sessionStatus: "active",
  expiresAtMs: EXPIRY + 10_000,
};
const token = await new SignJWT(claims).setProtectedHeader({ alg: "ES256", typ: "JWT" })
  .sign(keys.privateKey);
const bearer = "Bearer " + token;

function assert(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}

function testRequest(headers: HeadersInit) {
  let pulls = 0;
  const body = new ReadableStream<Uint8Array>({
    pull(controller) {
      pulls += 1;
      controller.enqueue(new TextEncoder().encode(BODY));
      controller.close();
    },
  }, { highWaterMark: 0 });
  const request = new Request("https://independent.invalid/request", {
    method: "POST",
    headers,
    body,
  });
  return { request, pulls: () => pulls };
}

function assertDenied(result: unknown): void {
  assert(result instanceof RequestAuthenticationDenied, "expected generic denial");
  assert(result.message === "Request authentication denied.", "unexpected message");
  assert(!("cause" in result), "unexpected cause");
  const diagnostic = String(result) + String(result.stack) + JSON.stringify(result);
  for (const marker of [CANARY, SUBJECT, SESSION, token, BODY]) {
    assert(!diagnostic.includes(marker), "unexpected synthetic diagnostic marker");
  }
}

async function assertBodyUntouched(input: ReturnType<typeof testRequest>): Promise<void> {
  assert(input.pulls() === 0 && !input.request.bodyUsed && input.request.body?.locked === false,
    "authentication must not pull or lock the request body");
  assert(await input.request.text() === BODY && input.pulls() === 1,
    "endpoint body must still be readable");
}

function observe<T>(value: Promise<T>): Promise<{ value?: T; error?: unknown }> {
  return value.then((result) => ({ value: result }), (error) => ({ error }));
}

async function duringLookup(after: number, sessionExpiry?: number) {
  let clock = START;
  let reads = 0;
  let calls = 0;
  const input = testRequest({ Authorization: bearer });
  const entered = Promise.withResolvers<Readonly<VerifiedIdentity>>();
  const resume = Promise.withResolvers<unknown>();
  const ongoing = observe(authenticateRequest(input.request, config, {
    async lookup(identity) {
      calls++;
      entered.resolve(identity);
      return await resume.promise;
    },
  }, () => {
    reads++;
    return clock;
  }));
  const identity = await Promise.race([
    entered.promise,
    ongoing.then(() => {
      throw new Error("preflight finished before the synthetic async lookup");
    }),
  ]);
  assert([calls, reads].join(",") === "1,1", "expected only the initial clock sample before lookup returns");
  assert(Reflect.ownKeys(identity).sort().join(",") === "sessionId,subject", "unexpected lookup claims");
  assert(identity.subject === SUBJECT && identity.sessionId === SESSION && Object.isFrozen(identity),
    "lookup receives only the frozen verified identity");
  clock = after;
  resume.resolve({ ...facts, expiresAtMs: sessionExpiry ?? facts.expiresAtMs });
  const result = await ongoing;
  assert(reads === 2 && calls === 1, "expected exactly two time samples and one lookup");
  await assertBodyUntouched(input);
  return result;
}

function checked(result: { value?: SessionStatusCheckEvidence; error?: unknown }, instant: number) {
  assert(!result.error && result.value?.kind === "session_status_checked", "expected a successful preflight");
  assert(result.value.checkedAtMs === instant && Object.isFrozen(result.value), "expected exact frozen observation");
  assert(Object.keys(result.value).sort().join(",") === "checkedAtMs,kind,sessionId,subject",
    "result exposed more than the point-in-time receipt");
}

Deno.test("awaited JWT expiration accepts one millisecond before and rejects equality", async () => {
  checked(await duringLookup(EXPIRY - 1), EXPIRY - 1);
  assertDenied((await duringLookup(EXPIRY)).error);
});

Deno.test("session expiry uses the same exact sample and rolling the clock back denies", async () => {
  const sessionEnd = START + 480;
  checked(await duringLookup(sessionEnd - 1, sessionEnd), sessionEnd - 1);
  assertDenied((await duringLookup(sessionEnd, sessionEnd)).error);
  assertDenied((await duringLookup(START - 1)).error);
});

Deno.test("malformed and duplicate auth headers and duplicate raw signed claims deny without reading a body", async () => {
  const laterExpiry = EXPIRY / 1_000 + 20;
  const escapedDuplicateExp = JSON.stringify(claims).slice(0, -1) + ', "e\\u0078p":' +
    String(laterExpiry) + '}';
  const signedDuplicate = await new CompactSign(new TextEncoder().encode(escapedDuplicateExp))
    .setProtectedHeader({ alg: "ES256", typ: "JWT" }).sign(keys.privateKey);
  const candidates: HeadersInit[] = [
    [["Authorization", bearer], ["authorization", bearer]],
    { Authorization: bearer + " " + token },
    { Authorization: "Bearer\t" + token },
    { Authorization: bearer + "=", "x-synthetic-other": token },
    { Authorization: "Bearer " + signedDuplicate },
  ];
  let calls = 0;
  for (const headers of candidates) {
    const input = testRequest(headers);
    const result = await observe(authenticateRequest(input.request, config, {
      lookup: () => {
        calls++;
        return Promise.resolve(facts);
      },
    }, () => START));
    assertDenied(result.error);
    await assertBodyUntouched(input);
  }
  assert(calls === 0, "malformed or ambiguous credentials must not reach the repository");
});

Deno.test("asynchronous repository errors deny without propagating a cause or touching the body", async () => {
  const request = testRequest({ Authorization: bearer });
  const error = new Error(CANARY);
  const result = await observe(authenticateRequest(request.request, config, {
    async lookup() {
      await Promise.resolve();
      throw error;
    },
  }, () => START));
  assert(result.error !== error, "repository error must not be forwarded");
  assertDenied(result.error);
  await assertBodyUntouched(request);
});
