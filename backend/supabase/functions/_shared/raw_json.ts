/**
 * Raw JSON boundary for server-side use only. This parser does not validate
 * endpoint schemas or authorize requests. Its limits are provisional.
 */
export const RAW_JSON_MAX_BYTES = 512 * 1024;
export const RAW_JSON_MAX_DEPTH = 64;
export const RAW_JSON_MAX_INTEGER_DIGITS = 1024;

/** Numeric token retained exactly; consumers must validate and convert explicitly. */
export class RawJsonNumber {
  readonly lexeme: string;

  constructor(lexeme: string) {
    this.lexeme = lexeme;
    Object.freeze(this);
  }
}

export type RawJsonValue =
  | null
  | boolean
  | string
  | RawJsonNumber
  | RawJsonValue[]
  | { [key: string]: RawJsonValue };

/** No rejected bytes, member names, numeric values, or underlying errors escape. */
export class InvalidRawJsonError extends Error {
  constructor() {
    super("Invalid JSON input.");
    this.name = "InvalidRawJsonError";
  }
}

/** Root depth is 0; each array element or object value adds one. */
export function parseRawJson(input: Uint8Array): RawJsonValue {
  try {
    if (
      !(input instanceof Uint8Array) || input.byteLength > RAW_JSON_MAX_BYTES
    ) {
      throw new InvalidRawJsonError();
    }
    // Copy caller-owned bytes before decoding. Preserve a BOM so JSON grammar
    // rejects it rather than silently accepting an alternate wire spelling.
    const bytes = Uint8Array.from(input);
    const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true })
      .decode(bytes);
    return new Parser(text).parse();
  } catch {
    throw new InvalidRawJsonError();
  }
}

class Parser {
  private index = 0;

  constructor(private readonly text: string) {}

  parse(): RawJsonValue {
    const value = this.value(0);
    this.whitespace();
    if (this.index !== this.text.length) throw new InvalidRawJsonError();
    return value;
  }

  private value(depth: number): RawJsonValue {
    if (depth > RAW_JSON_MAX_DEPTH) throw new InvalidRawJsonError();
    this.whitespace();
    const char = this.text[this.index];
    if (char === "{") return this.object(depth);
    if (char === "[") return this.array(depth);
    if (char === '"') return this.string();
    if (char === "-" || this.isDigit(char)) return this.number();
    if (this.takeLiteral("true")) return true;
    if (this.takeLiteral("false")) return false;
    if (this.takeLiteral("null")) return null;
    throw new InvalidRawJsonError();
  }

  private object(depth: number): { [key: string]: RawJsonValue } {
    this.index++;
    const result: { [key: string]: RawJsonValue } = Object.create(null);
    const seen = new Set<string>();
    this.whitespace();
    if (this.take("}")) return result;
    while (true) {
      this.whitespace();
      if (this.text[this.index] !== '"') throw new InvalidRawJsonError();
      const key = this.string();
      if (seen.has(key)) throw new InvalidRawJsonError();
      seen.add(key);
      this.whitespace();
      if (!this.take(":")) throw new InvalidRawJsonError();
      result[key] = this.value(depth + 1);
      this.whitespace();
      if (this.take("}")) return result;
      if (!this.take(",")) throw new InvalidRawJsonError();
    }
  }

  private array(depth: number): RawJsonValue[] {
    this.index++;
    const result: RawJsonValue[] = [];
    this.whitespace();
    if (this.take("]")) return result;
    while (true) {
      result.push(this.value(depth + 1));
      this.whitespace();
      if (this.take("]")) return result;
      if (!this.take(",")) throw new InvalidRawJsonError();
    }
  }

  private string(): string {
    const start = this.index++;
    while (this.index < this.text.length) {
      const code = this.text.charCodeAt(this.index);
      if (code < 0x20) throw new InvalidRawJsonError();
      if (code === 0x22) {
        this.index++;
        const decoded: unknown = JSON.parse(this.text.slice(start, this.index));
        if (typeof decoded !== "string" || !this.isScalarString(decoded)) {
          throw new InvalidRawJsonError();
        }
        return decoded;
      }
      if (code === 0x5c) this.index++;
      this.index++;
    }
    throw new InvalidRawJsonError();
  }

  private isScalarString(value: string): boolean {
    for (let i = 0; i < value.length; i++) {
      const code = value.charCodeAt(i);
      if (code >= 0xd800 && code <= 0xdbff) {
        const next = value.charCodeAt(++i);
        if (!(next >= 0xdc00 && next <= 0xdfff)) return false;
      } else if (code >= 0xdc00 && code <= 0xdfff) return false;
    }
    return true;
  }

  private number(): RawJsonNumber {
    const start = this.index;
    const negative = this.take("-");
    if (!this.take("0")) {
      const first = this.text[this.index];
      if (first === undefined || first < "1" || first > "9") {
        throw new InvalidRawJsonError();
      }
      this.index++;
      while (this.isDigit(this.text[this.index])) this.index++;
    }
    let floatingToken = false;
    if (this.take(".")) {
      floatingToken = true;
      if (!this.isDigit(this.text[this.index])) throw new InvalidRawJsonError();
      while (this.isDigit(this.text[this.index])) this.index++;
    }
    if (this.take("e") || this.take("E")) {
      floatingToken = true;
      if (!this.take("+")) this.take("-");
      if (!this.isDigit(this.text[this.index])) throw new InvalidRawJsonError();
      while (this.isDigit(this.text[this.index])) this.index++;
    }
    const lexeme = this.text.slice(start, this.index);
    // Bounded integer tokens remain exact lexemes; converting them here would
    // reject or round values that a downstream Int64 validator must assess.
    if (
      !floatingToken &&
      lexeme.length - (negative ? 1 : 0) > RAW_JSON_MAX_INTEGER_DIGITS
    ) {
      throw new InvalidRawJsonError();
    }
    // Fraction/exponent tokens follow the finite-double wire policy.
    if (floatingToken && !Number.isFinite(Number(lexeme))) {
      throw new InvalidRawJsonError();
    }
    return new RawJsonNumber(lexeme);
  }

  private isDigit(char: string | undefined): boolean {
    return char !== undefined && char >= "0" && char <= "9";
  }

  private whitespace(): void {
    while ([" ", "\t", "\n", "\r"].includes(this.text[this.index])) {
      this.index++;
    }
  }

  private take(value: string): boolean {
    if (this.text[this.index] !== value) return false;
    this.index++;
    return true;
  }

  private takeLiteral(value: string): boolean {
    if (!this.text.startsWith(value, this.index)) return false;
    this.index += value.length;
    return true;
  }
}
