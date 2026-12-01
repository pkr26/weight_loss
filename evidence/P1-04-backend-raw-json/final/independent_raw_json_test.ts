import { InvalidRawJsonError, parseRawJson, RawJsonNumber, RAW_JSON_MAX_BYTES, RAW_JSON_MAX_DEPTH, RAW_JSON_MAX_INTEGER_DIGITS } from "./raw_json.ts";

const enc = new TextEncoder();
function check(condition: unknown, message: string): asserts condition { if (!condition) throw new Error(message); }
function parsed(text: string) { return parseRawJson(enc.encode(text)); }
function reject(data: string | Uint8Array, label: string) {
  try { parseRawJson(typeof data === "string" ? enc.encode(data) : data); throw new Error(`accepted invalid ${label}`); }
  catch (error) {
    check(error instanceof InvalidRawJsonError, `wrong error for ${label}`);
    const described = [String(error), error.stack ?? "", JSON.stringify(error, Object.getOwnPropertyNames(error))].join(" ");
    check(!described.includes("SECRET_CANARY"), `input leaked for ${label}`);
    check(error.cause === undefined, `unexpected cause for ${label}`);
  }
}

Deno.test("independent unique keys, escaping, unicode and prototype safety", () => {
  const invalid = [
    '{"x":1,"x":1}', '{"x":1,"\\u0078":2}',
    '{"a":[{"x":1,"x":2}]}', '{"😀":1,"\\ud83d\\ude00":2}',
    '{"v":"\\ud800"}', '{"v":"\\udc00"}', '{"\\ud800":1}',
    '{"v":["\\ud800"]}', '{"v":"\\ud800x"}', '{"v":"\\udc00\\ud800"}',
  ];
  invalid.forEach((input, i) => reject(input, `unicode-or-duplicate-${i}`));
  const obj = parsed('{"é":1,"e\\u0301":2,"😀":"\\ud83d\\ude00","__proto__":{"polluted":true},"constructor":3}') as Record<string, unknown>;
  check(Object.getPrototypeOf(obj) === null, "object prototype must be null");
  check(Object.keys(obj).length === 5 && obj["😀"] === "😀", "Unicode members should preserve distinct scalar sequences");
  check(Object.hasOwn(obj, "__proto__") && ({} as Record<string, unknown>).polluted === undefined, "prototype key escaped containment");
  check(Array.isArray(parsed('[{"x":1},{"x":2}]')), "same name in separate objects must be accepted");
});

Deno.test("independent exact number lexemes and integer bounds", () => {
  check(RAW_JSON_MAX_INTEGER_DIGITS === 1024, "unexpected integer bound");
  const values = ["0", "-0", "1.0", "1e0", "-2.5E-7", "9007199254740993", "9223372036854775807", "9".repeat(310), "9".repeat(1024), "-" + "9".repeat(1024)];
  for (const token of values) {
    const value = parsed(token);
    check(value instanceof RawJsonNumber && value.lexeme === token && Object.isFrozen(value), "numeric lexeme not preserved: " + token.length);
  }
  reject("9".repeat(1025), "integer-limit-positive");
  reject("-" + "9".repeat(1025), "integer-limit-negative");
  for (const s of ["1e309", "-1e309", "NaN", "Infinity", "-Infinity", "+1", "01", "1.", ".1"]) reject(s, "invalid-number");
});

Deno.test("independent exact byte and nesting limits", () => {
  check(RAW_JSON_MAX_BYTES === 512 * 1024 && RAW_JSON_MAX_DEPTH === 64, "unexpected parser limits");
  const exact = '"' + "a".repeat(RAW_JSON_MAX_BYTES - 2) + '"';
  check(typeof parsed(exact) === "string", "exact byte limit must pass");
  reject('"' + "a".repeat(RAW_JSON_MAX_BYTES - 1) + '"', "body-over-limit");
  const unicodeExact = '"' + "é".repeat((RAW_JSON_MAX_BYTES - 2) / 2) + '"';
  check(enc.encode(unicodeExact).byteLength === RAW_JSON_MAX_BYTES, "bad test fixture");
  check(typeof parsed(unicodeExact) === "string", "multi-byte exact limit must pass");
  reject(unicodeExact.slice(0, -1) + "a\"", "multibyte-over-limit");
  check(Array.isArray(parsed("[".repeat(64) + "0" + "]".repeat(64))), "depth 64 must pass");
  reject("[".repeat(65) + "0" + "]".repeat(65), "depth-65");
});

Deno.test("independent malformed bytes and error canaries", () => {
  for (const s of ['{"x":"SECRET_CANARY","x":1}', '{"SECRET_CANARY":', '{"x":"SECRET_CANARY\n"}', '{"x":1,}', '[1,]', 'true false', '\ufeff{}', '"\\uXXXX"']) reject(s, "malformed");
  const prefix = enc.encode('{"x":"SECRET_CANARY');
  const bytes = new Uint8Array(prefix.length + 3); bytes.set(prefix); bytes.set([0xff, 0x22, 0x7d], prefix.length);
  reject(bytes, "invalid-utf8");
  reject(null as unknown as Uint8Array, "invalid-input-type");
  const input = enc.encode('{"n":1}'); const result = parseRawJson(input) as Record<string, unknown>;
  input.fill(0); check(result.n instanceof RawJsonNumber && result.n.lexeme === "1", "result must not alias caller bytes");
});

Deno.test("independent cross-runtime raw input matrix", async () => {
  const root = new URL("./", import.meta.url);
  const metadata = JSON.parse(await Deno.readTextFile(new URL("raw-matrix.json", root))) as { name: string; file: string; expected: boolean }[];
  check(metadata.length >= 180, "missing cross-runtime cases");
  for (const c of metadata) {
    const input = await Deno.readFile(new URL("cases/" + c.file, root));
    let accepted = true;
    try { parseRawJson(input); } catch { accepted = false; }
    check(accepted === c.expected, "cross-runtime mismatch: " + c.name + " expected=" + c.expected + " actual=" + accepted);
  }
});
