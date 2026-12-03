/** Signed-token identity evidence only. This does not authorize a request. */
import { jwtVerify } from "jose";
import { parseRawJson, RawJsonNumber, type RawJsonValue } from "./raw_json.ts";

export const MAX_IDENTITY_TOKEN_CHARS = 16 * 1024;
const MAX_PART_CHARS = 12 * 1024;
const MAX_NUMERIC_DATE = 253_402_300_799;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const BASE64URL = /^[A-Za-z0-9_-]+$/;

export interface IdentityVerificationConfiguration {
  /** Trusted, out-of-band P-256 verification key; never supplied by the JWT. */
  readonly publicKey: CryptoKey;
  readonly issuer: string;
  readonly audience: string;
  /** Trusted server time, injected so expiry behavior is deterministic in tests. */
  readonly now: Date;
}

export interface VerifiedIdentity {
  readonly subject: string;
  readonly sessionId: string;
}

/** Deliberately does not include input, claims, a cause, or library error details. */
export class InvalidIdentityTokenError extends Error {
  constructor() {
    super("Invalid identity token.");
    this.name = "InvalidIdentityTokenError";
  }
}

function fail(): never {
  throw new InvalidIdentityTokenError();
}

function object(value: RawJsonValue): { [key: string]: RawJsonValue } {
  if (
    value === null || typeof value !== "object" || Array.isArray(value) ||
    value instanceof RawJsonNumber
  ) fail();
  return value;
}

function decodePart(part: string): Uint8Array {
  if (
    !part || part.length > MAX_PART_CHARS || !BASE64URL.test(part) ||
    part.length % 4 === 1
  ) fail();
  const padding = "=".repeat((4 - part.length % 4) % 4);
  const binary = atob(part.replaceAll("-", "+").replaceAll("_", "/") + padding);
  const bytes = Uint8Array.from(binary, (char) => char.charCodeAt(0));
  const canonical = btoa(binary).replaceAll("+", "-").replaceAll("/", "_")
    .replace(/=+$/, "");
  if (canonical !== part) fail();
  return bytes;
}

function numericDate(value: RawJsonValue | undefined): number {
  if (
    !(value instanceof RawJsonNumber) || !/^(0|[1-9][0-9]*)$/.test(value.lexeme)
  ) fail();
  const result = Number(value.lexeme);
  if (!Number.isSafeInteger(result) || result > MAX_NUMERIC_DATE) fail();
  return result;
}

function identifier(value: RawJsonValue | undefined): string {
  if (typeof value !== "string" || !UUID.test(value)) fail();
  return value;
}

/** Fixed ES256 profile; the token cannot select a key, algorithm, or URL. */
export async function verifyIdentity(
  token: string,
  configuration: IdentityVerificationConfiguration,
): Promise<VerifiedIdentity> {
  return (await verifyIdentityAndExpiry(token, configuration)).identity;
}

/** Server-only verified token facts for a freshness check after an await. */
export async function verifyIdentityAndExpiry(
  token: string,
  configuration: IdentityVerificationConfiguration,
): Promise<Readonly<{ identity: VerifiedIdentity; expiresAtMs: number }>> {
  try {
    const key = configuration.publicKey;
    const issuer = configuration.issuer;
    const audience = configuration.audience;
    const nowMillis = configuration.now.getTime();
    if (
      !(key instanceof CryptoKey) || key.type !== "public" ||
      key.algorithm.name !== "ECDSA" ||
      (key.algorithm as EcKeyAlgorithm).namedCurve !== "P-256" ||
      !key.usages.includes("verify") ||
      typeof issuer !== "string" || issuer.length === 0 ||
      issuer.length > 2048 ||
      typeof audience !== "string" || audience.length === 0 ||
      audience.length > 256 ||
      !Number.isFinite(nowMillis) || nowMillis < 0 ||
      nowMillis > MAX_NUMERIC_DATE * 1000 ||
      typeof token !== "string" || token.length === 0 ||
      token.length > MAX_IDENTITY_TOKEN_CHARS
    ) fail();

    const parts = token.split(".");
    if (parts.length !== 3) fail();
    const header = object(parseRawJson(decodePart(parts[0])));
    const claims = object(parseRawJson(decodePart(parts[1])));
    if (decodePart(parts[2]).byteLength !== 64) fail();
    if (
      Object.keys(header).some((name) =>
        !["alg", "typ", "kid"].includes(name)
      ) ||
      header.alg !== "ES256" || header.typ !== "JWT" ||
      (header.kid !== undefined &&
        (typeof header.kid !== "string" || header.kid.length === 0 ||
          header.kid.length > 256))
    ) fail();
    const subject = identifier(claims.sub);
    const sessionId = identifier(claims.session_id);
    const expiresAt = numericDate(claims.exp);
    if (claims.nbf !== undefined) numericDate(claims.nbf);
    if (
      claims.iat !== undefined &&
      numericDate(claims.iat) > Math.floor(nowMillis / 1000)
    ) fail();
    if (claims.iss !== issuer) fail();
    if (typeof claims.aud === "string") {
      if (claims.aud !== audience) fail();
    } else if (
      !Array.isArray(claims.aud) || claims.aud.length === 0 ||
      claims.aud.length > 32 ||
      claims.aud.some((value) =>
        typeof value !== "string" || value.length === 0 || value.length > 256
      ) ||
      !claims.aud.includes(audience)
    ) fail();

    const verified = await jwtVerify(token, key, {
      algorithms: ["ES256"],
      issuer,
      audience,
      requiredClaims: ["iss", "aud", "exp", "sub", "session_id"],
      currentDate: new Date(nowMillis),
      clockTolerance: 0,
    });
    if (
      verified.payload.sub !== subject ||
      verified.payload.session_id !== sessionId ||
      verified.payload.exp !== expiresAt
    ) fail();
    return Object.freeze({
      identity: Object.freeze({ subject, sessionId }),
      expiresAtMs: expiresAt * 1_000,
    });
  } catch {
    throw new InvalidIdentityTokenError();
  }
}
