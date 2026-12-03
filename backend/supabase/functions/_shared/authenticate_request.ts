import { checkSessionStatus } from "./session_status.ts";
import type {
  SessionStatusCheckEvidence,
  TrustedSessionRepository,
} from "./session_status.ts";
import {
  MAX_IDENTITY_TOKEN_CHARS,
  verifyIdentityAndExpiry,
} from "./verify_identity.ts";
import type { IdentityVerificationConfiguration } from "./verify_identity.ts";

const BEARER_JWT = /^Bearer +([A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+){2})$/i;

export class RequestAuthenticationDenied extends Error {
  constructor() {
    super("Request authentication denied.");
    this.name = "RequestAuthenticationDenied";
  }
}

/** Point-in-time signed identity and active-session evidence for a request. */
export async function authenticateRequest(
  request: Request,
  config: Omit<IdentityVerificationConfiguration, "now">,
  repository: TrustedSessionRepository,
  clock: () => number,
): Promise<SessionStatusCheckEvidence> {
  try {
    const header = request.headers.get("authorization");
    if (
      !header || header.length > MAX_IDENTITY_TOKEN_CHARS + "Bearer ".length
    ) {
      throw new RequestAuthenticationDenied();
    }
    const match = BEARER_JWT.exec(header);
    if (!match) throw new RequestAuthenticationDenied();

    const startedAtMs = clock();
    if (!Number.isSafeInteger(startedAtMs)) {
      throw new RequestAuthenticationDenied();
    }
    const verified = await verifyIdentityAndExpiry(match[1], {
      publicKey: config.publicKey,
      issuer: config.issuer,
      audience: config.audience,
      now: new Date(startedAtMs),
    });
    const evidence = await checkSessionStatus(
      verified.identity,
      repository,
      clock,
    );
    if (
      evidence.checkedAtMs < startedAtMs ||
      evidence.checkedAtMs >= verified.expiresAtMs
    ) throw new RequestAuthenticationDenied();
    return evidence;
  } catch {
    throw new RequestAuthenticationDenied();
  }
}
