import {
  InvalidRawJsonError,
  parseRawJson,
  RAW_JSON_MAX_BYTES,
  RAW_JSON_MAX_DEPTH,
  RAW_JSON_MAX_INTEGER_DIGITS,
  RawJsonNumber,
} from "./raw_json.ts";

const bytes = (text: string) => new TextEncoder().encode(text);

function assert(
  condition: unknown,
  message = "Assertion failed",
): asserts condition {
  if (!condition) throw new Error(message);
}

function expectInvalid(input: Uint8Array, canary = "SECRET_CANARY"): void {
  try {
    parseRawJson(input);
  } catch (error) {
    assert(error instanceof InvalidRawJsonError);
    assert(!String(error).includes(canary));
    assert(!String(error.stack).includes(canary));
    assert(!(error as Error & { cause?: unknown }).cause);
    return;
  }
  throw new Error("Invalid input was accepted");
}

Deno.test("reads the shared synthetic fast-end fixture without changing numeric tokens", async () => {
  const fixture = await Deno.readFile(
    new URL("../../../../Contracts/v1/fixtures/fast-end.json", import.meta.url),
  );
  const result = parseRawJson(fixture);
  assert(
    result !== null && typeof result === "object" && !Array.isArray(result),
  );
  assert(!(result instanceof RawJsonNumber));
  assert(
    result.type === "fast.end" && result.aggregate_type === "fast_session",
  );
  assert(
    result.schema_version instanceof RawJsonNumber &&
      result.schema_version.lexeme === "1",
  );
  const precondition = result.precondition;
  assert(
    precondition !== null && typeof precondition === "object" &&
      !Array.isArray(precondition),
  );
  assert(!(precondition instanceof RawJsonNumber));
  assert(
    precondition.revision instanceof RawJsonNumber &&
      precondition.revision.lexeme === "4",
  );
});

Deno.test("preserves numeric tokens, including full Int64 and decimal/exponent forms", () => {
  const result = parseRawJson(
    bytes("[9223372036854775807,1,1.0,1e0,-0,1e-9999]"),
  );
  assert(Array.isArray(result));
  const numbers = result.map((entry) => {
    assert(entry instanceof RawJsonNumber);
    return entry.lexeme;
  });
  assert(numbers.join(",") === "9223372036854775807,1,1.0,1e0,-0,1e-9999");
  assert(Object.isFrozen(result[0]));
  const hugeInteger = "1" + "0".repeat(400);
  const parsedHuge = parseRawJson(bytes(hugeInteger));
  assert(
    parsedHuge instanceof RawJsonNumber && parsedHuge.lexeme === hugeInteger,
  );
});

Deno.test("rejects repeated decoded keys at every depth, including escape-equivalent names", () => {
  for (
    const text of [
      '{"x":1,"x":2}',
      '{"x":2,"x":1}',
      '{"type":1,"\\u0074ype":2}',
      '{"a":[{"b":1,"b":2}]}',
      '{"😀":1,"\\ud83d\\ude00":2}',
    ]
  ) expectInvalid(bytes(text));
  const valid = parseRawJson(
    bytes('{"é":1,"e\\u0301":2,"a":{"x":1},"b":{"x":2}}'),
  );
  assert(valid !== null && typeof valid === "object" && !Array.isArray(valid));
  assert(!(valid instanceof RawJsonNumber));
  assert(Object.keys(valid).length === 4);
});

Deno.test("bounds plain integer digits without losing valid lexemes or exposing input", () => {
  const digits = "1".repeat(RAW_JSON_MAX_INTEGER_DIGITS);
  for (const token of [digits, "-" + digits]) {
    const parsed = parseRawJson(bytes(token));
    assert(parsed instanceof RawJsonNumber && parsed.lexeme === token);
  }
  for (const token of [digits + "1", "-" + digits + "1"]) {
    expectInvalid(bytes('{"SECRET_CANARY":' + token + "}"));
  }
});

Deno.test("rejects invalid UTF-8, malformed JSON, unpaired surrogates, and unsafe numbers", () => {
  for (
    const text of [
      "",
      "{",
      '{"a":1,}',
      "[1,]",
      '"\\ud800"',
      '"\\udc00"',
      '{"\\ud800":1}',
      "NaN",
      "Infinity",
      "-Infinity",
      "1e309",
      "-1e309",
      "01",
      "1.",
      "1e",
      "+1",
      '"SECRET_CANARY\\uZZZZ"',
      '{"SECRET_CANARY":',
    ]
  ) expectInvalid(bytes(text));
  expectInvalid(new Uint8Array([0xc0, 0xaf]));
  expectInvalid(new Uint8Array([0xef, 0xbb, 0xbf, 0x6e, 0x75, 0x6c, 0x6c]));
});

Deno.test("enforces byte and nesting limits including exact boundaries", () => {
  const limit = bytes(" ".repeat(RAW_JSON_MAX_BYTES - 4) + "null");
  assert(
    limit.byteLength === RAW_JSON_MAX_BYTES && parseRawJson(limit) === null,
  );
  expectInvalid(bytes(" ".repeat(RAW_JSON_MAX_BYTES - 3) + "null"));
  const nested = (count: number) => "[".repeat(count) + "0" + "]".repeat(count);
  assert(Array.isArray(parseRawJson(bytes(nested(RAW_JSON_MAX_DEPTH)))));
  expectInvalid(bytes(nested(RAW_JSON_MAX_DEPTH + 1)));
});

Deno.test("object keys cannot mutate prototypes and parse errors expose no input", () => {
  const result = parseRawJson(
    bytes('{"__proto__":{"polluted":true},"constructor":"safe"}'),
  );
  assert(
    result !== null && typeof result === "object" && !Array.isArray(result),
  );
  assert(!(result instanceof RawJsonNumber));
  assert(Object.getPrototypeOf(result) === null);
  assert(Object.hasOwn(result, "__proto__"));
  assert(!Object.hasOwn(Object.prototype, "polluted"));
  expectInvalid(bytes('{"SECRET_CANARY":1,"SECRET_CANARY":2}'));
});
