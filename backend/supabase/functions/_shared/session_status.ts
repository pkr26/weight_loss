/** Live-session status evidence, not authorization for any operation or object. */
import type { VerifiedIdentity } from "./verify_identity.ts";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const MAX_TIME_MS = 253_402_300_799_999;
const FACT_KEYS = [
  "subject",
  "sessionId",
  "accountStatus",
  "sessionStatus",
  "expiresAtMs",
] as const;

/** Implementations must read current account/session facts from a trusted source. */
export interface TrustedSessionRepository {
  lookup(identity: Readonly<VerifiedIdentity>): Promise<unknown>;
}

/** Point-in-time evidence only; it is not permission for a later operation. */
export interface SessionStatusCheckEvidence {
  readonly kind: "session_status_checked";
  readonly subject: string;
  readonly sessionId: string;
  readonly checkedAtMs: number;
}

/** Never exposes lookup inputs, repository errors, session facts or a cause. */
export class SessionStatusCheckDenied extends Error {
  constructor() {
    super("Session status check denied.");
    this.name = "SessionStatusCheckDenied";
  }
}

function deny(): never {
  throw new SessionStatusCheckDenied();
}
function validId(value: unknown): value is string {
  return typeof value === "string" && value.length === 36 && UUID.test(value);
}
function validTime(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) &&
    value >= 0 && value <= MAX_TIME_MS;
}
function factsRecord(value: unknown): Record<string, unknown> {
  if (value === null || typeof value !== "object" || Array.isArray(value)) {
    deny();
  }
  const proto = Object.getPrototypeOf(value);
  if (proto !== Object.prototype && proto !== null) deny();
  const keys = Reflect.ownKeys(value);
  if (
    keys.length !== FACT_KEYS.length ||
    keys.some((key) =>
      typeof key !== "string" ||
      !FACT_KEYS.includes(key as typeof FACT_KEYS[number])
    )
  ) deny();
  const descriptors = Object.getOwnPropertyDescriptors(value);
  for (const key of FACT_KEYS) {
    const descriptor = descriptors[key];
    if (!descriptor || !("value" in descriptor)) deny();
  }
  return Object.fromEntries(
    FACT_KEYS.map((key) => [key, descriptors[key].value]),
  );
}

/**
 * The caller must pass identity returned by the JWT verifier; its TypeScript
 * interface is structural and is not itself proof of signature verification.
 * A later sensitive transaction must independently recheck current state.
 */
export async function checkSessionStatus(
  identity: VerifiedIdentity,
  repository: TrustedSessionRepository,
  clock: () => number,
): Promise<SessionStatusCheckEvidence> {
  try {
    const subject: unknown = identity.subject;
    const sessionId: unknown = identity.sessionId;
    if (
      !validId(subject) || !validId(sessionId) || typeof clock !== "function" ||
      typeof repository?.lookup !== "function"
    ) deny();
    const raw = await repository.lookup(Object.freeze({ subject, sessionId }));
    const facts = factsRecord(raw);
    // Read time after the await, so a session expiring during lookup is denied.
    const checkedAtMs: unknown = clock();
    if (
      facts.subject !== subject || facts.sessionId !== sessionId ||
      facts.accountStatus !== "active" || facts.sessionStatus !== "active" ||
      !validTime(checkedAtMs) || !validTime(facts.expiresAtMs) ||
      facts.expiresAtMs <= checkedAtMs
    ) deny();
    return Object.freeze({
      kind: "session_status_checked",
      subject,
      sessionId,
      checkedAtMs,
    });
  } catch {
    throw new SessionStatusCheckDenied();
  }
}
