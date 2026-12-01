import {
  checkSessionStatus,
  SessionStatusCheckDenied,
  type TrustedSessionRepository,
} from "./session_status.ts";
import type { VerifiedIdentity } from "./verify_identity.ts";

const SUBJECT = "00000000-0000-7000-8000-000000000001";
const SESSION = "00000000-0000-8000-8000-000000000002";
const OTHER = "00000000-0000-7000-8000-000000000003";
const NOW = 1_900_000_000_000;
const CANARY = "SECRET_CANARY_SESSION_FACT";
const identity: VerifiedIdentity = { subject: SUBJECT, sessionId: SESSION };
const facts = {
  subject: SUBJECT,
  sessionId: SESSION,
  accountStatus: "active",
  sessionStatus: "active",
  expiresAtMs: NOW + 1,
};
const repository = (result: unknown): TrustedSessionRepository => ({
  lookup: () => Promise.resolve(result),
});
function assert(
  condition: unknown,
  message = "assertion failed",
): asserts condition {
  if (!condition) throw new Error(message);
}
async function denied(fn: () => Promise<unknown>): Promise<void> {
  try {
    await fn();
    throw new Error("invalid session was accepted");
  } catch (error) {
    assert(error instanceof SessionStatusCheckDenied, "unexpected error type");
    assert(error.message === "Session status check denied.");
    assert(!String(error).includes(CANARY) && !error.stack?.includes(CANARY));
    assert(!("cause" in error));
  }
}

Deno.test("matching active facts yield minimal immutable point-in-time evidence", async () => {
  let seen: Readonly<VerifiedIdentity> | undefined;
  const result = await checkSessionStatus(identity, {
    lookup: (request) => {
      seen = request;
      return Promise.resolve(facts);
    },
  }, () => NOW);
  assert(
    seen?.subject === SUBJECT && seen?.sessionId === SESSION &&
      Object.isFrozen(seen),
  );
  assert(
    result.kind === "session_status_checked" && result.subject === SUBJECT &&
      result.sessionId === SESSION && result.checkedAtMs === NOW,
  );
  assert(
    Object.isFrozen(result) &&
      Object.keys(result).sort().join(",") ===
        "checkedAtMs,kind,sessionId,subject",
  );
});

Deno.test("binding, explicit active states, and expiration fail closed", async () => {
  for (
    const raw of [
      null,
      undefined,
      {},
      [],
      { ...facts, subject: OTHER },
      { ...facts, sessionId: OTHER },
      { ...facts, subject: CANARY },
      { ...facts, sessionId: "" },
      { ...facts, accountStatus: "disabled" },
      { ...facts, accountStatus: "deleted" },
      { ...facts, accountStatus: null },
      { ...facts, accountStatus: undefined },
      { ...facts, sessionStatus: "revoked" },
      { ...facts, sessionStatus: "expired" },
      { ...facts, sessionStatus: false },
      { ...facts, sessionStatus: undefined },
      { ...facts, expiresAtMs: NOW },
      { ...facts, expiresAtMs: NOW - 1 },
      { ...facts, expiresAtMs: null },
      { ...facts, expiresAtMs: "1900000000001" },
      { ...facts, expiresAtMs: 1.5 },
      { ...facts, expiresAtMs: -1 },
      { ...facts, expiresAtMs: Infinity },
      { ...facts, expiresAtMs: 253_402_300_800_000 },
      { ...facts, unwanted: CANARY },
    ]
  ) {
    await denied(() =>
      checkSessionStatus(identity, repository(raw), () => NOW)
    );
  }
});

Deno.test("invalid clocks, malformed identities, lookup errors and accessors deny without leaks", async () => {
  for (const time of [NaN, Infinity, -1, 0.5, 253_402_300_800_000]) {
    await denied(() =>
      checkSessionStatus(identity, repository(facts), () => time)
    );
  }
  let invoked = false;
  const never: TrustedSessionRepository = {
    lookup: () => {
      invoked = true;
      return Promise.resolve(facts);
    },
  };
  for (
    const value of [
      "",
      SUBJECT + "\n",
      CANARY,
      "ABCDEF12-0000-7000-8000-000000000001",
    ]
  ) {
    await denied(() =>
      checkSessionStatus(
        { subject: value, sessionId: SESSION },
        never,
        () => NOW,
      )
    );
  }
  assert(!invoked);
  await denied(() =>
    checkSessionStatus(identity, {
      lookup: () => Promise.reject(new Error(CANARY)),
    }, () => NOW)
  );
  await denied(() =>
    checkSessionStatus(identity, repository(facts), () => {
      throw new Error(CANARY);
    })
  );
  let accessed = false;
  const evil = {
    ...facts,
    get sessionStatus() {
      accessed = true;
      throw new Error(CANARY);
    },
  };
  await denied(() => checkSessionStatus(identity, repository(evil), () => NOW));
  assert(!accessed, "repository getter was invoked");
});

Deno.test("clock is sampled after delayed lookup, and equality at expiry denies", async () => {
  let resolve!: (value: unknown) => void;
  let time = NOW;
  const waiting = checkSessionStatus(identity, {
    lookup: () =>
      new Promise((done) => {
        resolve = done;
      }),
  }, () => time);
  time = NOW + 1;
  resolve(facts);
  await denied(() => waiting);
});

Deno.test("time range accepts maximum valid expiry only before it", async () => {
  const max = 253_402_300_799_999;
  const result = await checkSessionStatus(
    identity,
    repository({ ...facts, expiresAtMs: max }),
    () => max - 1,
  );
  assert(result.checkedAtMs === max - 1);
  await denied(() =>
    checkSessionStatus(
      identity,
      repository({ ...facts, expiresAtMs: max }),
      () => max,
    )
  );
});
