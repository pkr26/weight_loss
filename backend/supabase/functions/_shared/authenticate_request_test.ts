import { SignJWT } from "jose";
import {
  authenticateRequest,
  RequestAuthenticationDenied,
} from "./authenticate_request.ts";
import type { TrustedSessionRepository } from "./session_status.ts";
import { MAX_IDENTITY_TOKEN_CHARS } from "./verify_identity.ts";

const SECONDS = 1_900_000_000;
const NOW = SECONDS * 1_000;
const SUBJECT = "00000000-0000-4000-8000-000000000001";
const SESSION = "00000000-0000-4000-8000-000000000002";
const CANARY = "SYNTHETIC_AUTH_ERROR_CANARY";
const keys = await crypto.subtle.generateKey(
  { name: "ECDSA", namedCurve: "P-256" },
  false,
  ["sign", "verify"],
);
const config = {
  publicKey: keys.publicKey,
  issuer: "https://auth.synthetic.invalid",
  audience: "authenticated",
};
const active = {
  subject: SUBJECT,
  sessionId: SESSION,
  accountStatus: "active",
  sessionStatus: "active",
  expiresAtMs: NOW + 20_000,
};

function assert(condition: unknown): asserts condition {
  if (!condition) throw new Error("Assertion failed.");
}

function signed(exp = SECONDS + 10): Promise<string> {
  return new SignJWT({
    iss: config.issuer,
    aud: config.audience,
    sub: SUBJECT,
    session_id: SESSION,
    exp,
  }).setProtectedHeader({ alg: "ES256", typ: "JWT" }).sign(keys.privateKey);
}

function request(headers?: HeadersInit): Request {
  return new Request("https://gateway.synthetic.invalid/fixture", {
    method: "POST",
    body: "synthetic body",
    headers,
  });
}

async function rejects(
  input: Request,
  repository: TrustedSessionRepository,
  time = () => NOW,
): Promise<void> {
  try {
    await authenticateRequest(input, config, repository, time);
  } catch (error) {
    assert(error instanceof RequestAuthenticationDenied);
    assert(error.message === "Request authentication denied.");
    assert(!("cause" in error) && !String(error.stack).includes(CANARY));
    return;
  }
  throw new Error("Denied request was accepted.");
}

Deno.test("a valid request sends minimal verified IDs to the repository and keeps the body fresh", async () => {
  const token = await signed();
  const input = request({ Authorization: `bEaReR  ${token}` });
  const result = await authenticateRequest(input, config, {
    lookup(identity) {
      assert(identity.subject === SUBJECT && identity.sessionId === SESSION);
      assert(Object.keys(identity).sort().join(",") === "sessionId,subject");
      assert(Object.isFrozen(identity));
      return Promise.resolve(active);
    },
  }, () => NOW);
  assert(
    result.kind === "session_status_checked" && result.checkedAtMs === NOW,
  );
  assert(Object.isFrozen(result));
  assert(!input.bodyUsed && await input.text() === "synthetic body");
});

Deno.test("missing, ambiguous and malformed headers never reach session lookup", async () => {
  const token = await signed();
  let lookups = 0;
  const repository = {
    lookup() {
      lookups++;
      return Promise.resolve(active);
    },
  };
  const duplicate = new Headers({ Authorization: `Bearer ${token}` });
  duplicate.append("Authorization", `Bearer ${token}`);
  const inputs = [
    request(),
    request(duplicate),
    request({ Authorization: `Basic ${token}` }),
    request({ Authorization: `Bearer\t${token}` }),
    request({ Authorization: `Bearer "${token}"` }),
    request({ Authorization: `Bearer ${token},` }),
    request({ Authorization: `Bearer ${CANARY}` }),
    request({
      Authorization: `Bearer ${"A".repeat(MAX_IDENTITY_TOKEN_CHARS)}.B.C`,
    }),
  ];
  for (const input of inputs) await rejects(input, repository);
  assert(lookups === 0);
});

Deno.test("forged and already expired tokens never reach session lookup", async () => {
  const token = await signed();
  const parts = token.split(".");
  parts[2] = (parts[2][0] === "A" ? "B" : "A") + parts[2].slice(1);
  let lookups = 0;
  const repository = {
    lookup() {
      lookups++;
      return Promise.resolve(active);
    },
  };
  await rejects(
    request({ Authorization: `Bearer ${parts.join(".")}` }),
    repository,
  );
  await rejects(
    request({ Authorization: `Bearer ${await signed(SECONDS)}` }),
    repository,
  );
  assert(lookups === 0);
});

Deno.test("signed token expiry during lookup denies at its exact boundary", async () => {
  const token = await signed();
  let now = NOW;
  let lookups = 0;
  const repository = {
    async lookup() {
      lookups++;
      await Promise.resolve();
      now = NOW + 10_000;
      return active;
    },
  };
  await rejects(
    request({ Authorization: `Bearer ${token}` }),
    repository,
    () => now,
  );
  assert(lookups === 1);
});

Deno.test("session expiry, revoked facts and repository errors share a safe denial", async () => {
  const token = await signed();
  const input = request({ Authorization: `Bearer ${token}` });
  let now = NOW;
  await rejects(input, {
    lookup() {
      now = NOW + 2_000;
      return Promise.resolve({ ...active, expiresAtMs: now });
    },
  }, () => now);
  await rejects(input, {
    lookup: () => Promise.resolve({ ...active, sessionStatus: "revoked" }),
  });
  await rejects(input, {
    lookup: () => Promise.resolve({ ...active, subject: CANARY }),
  });
  await rejects(input, { lookup: () => Promise.reject(new Error(CANARY)) });
});

Deno.test("a clock moving backwards during lookup cannot authenticate", async () => {
  const token = await signed();
  let now = NOW;
  const input = request({ Authorization: `Bearer ${token}` });
  await rejects(input, {
    lookup() {
      now--;
      return Promise.resolve(active);
    },
  }, () => now);
});
