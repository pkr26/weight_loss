// This checks lexical preservation only. The raw parser is not a schema validator.
import { InvalidRawJsonError, parseRawJson, RawJsonNumber } from "file:///Users/tim/Desktop/zero/weight_loss/backend/supabase/functions/_shared/raw_json.ts";

function assert(value: unknown): asserts value { if (!value) throw new Error("synthetic assertion failed"); }
function parse(text: string): Record<string, unknown> {
  const value = parseRawJson(new TextEncoder().encode(text));
  assert(value !== null && typeof value === "object" && !Array.isArray(value) && !(value instanceof RawJsonNumber));
  return value;
}
Deno.test("absent, null and unknown values remain distinct for downstream schema validation", () => {
  for (const [input, hasReason, expected] of [
    ['{"payload":{"end_at":"2026-11-14T16:00:00.000Z"}}', false, undefined],
    ['{"payload":{"end_reason":null}}', true, null],
    ['{"payload":{"end_reason":"goal"}}', true, "goal"],
    ['{"payload":{"end_reason":"synthetic-unknown"}}', true, "synthetic-unknown"],
    ['{"payload":{"end_reason":true}}', true, true],
  ] as const) {
    const result = parse(input), payload = result.payload;
    assert(payload !== null && typeof payload === "object" && !Array.isArray(payload) && !(payload instanceof RawJsonNumber));
    assert(Object.hasOwn(payload, "end_reason") === hasReason);
    assert((payload as Record<string, unknown>).end_reason === expected);
  }
});
Deno.test("numbers retain lexical form and escaped duplicate keys fail closed", () => {
  const parsed = parse('{"schema_version":1.0,"revision":4e0}');
  assert(parsed.schema_version instanceof RawJsonNumber && parsed.schema_version.lexeme === "1.0");
  assert(parsed.revision instanceof RawJsonNumber && parsed.revision.lexeme === "4e0");
  try {
    parse('{"payload":{"end_reason":"goal","\\u0065nd_reason":"other"}}');
    throw new Error("duplicate accepted");
  } catch (error) { assert(error instanceof InvalidRawJsonError); }
});
Deno.test("actual bundled-source fixture omits the reason", async () => {
  const text = await Deno.readTextFile("/Users/tim/Desktop/zero/weight_loss/Contracts/v1/fixtures/fast-end-no-reason.json");
  const payload = parse(text).payload;
  assert(payload !== null && typeof payload === "object" && !Array.isArray(payload) && !(payload instanceof RawJsonNumber));
  assert(!Object.hasOwn(payload, "end_reason"));
});
