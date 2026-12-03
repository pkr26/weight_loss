import { readJsonBody } from "./read_json_body.ts";
import { RAW_JSON_MAX_BYTES, RawJsonNumber } from "./raw_json.ts";

const bytes = (text: string) => new TextEncoder().encode(text);

function assert(condition: unknown): asserts condition {
  if (!condition) throw new Error("Assertion failed");
}

function request(body: BodyInit | null, contentLength?: string): Request {
  return new Request("http://localhost/synthetic", {
    method: "POST",
    body,
    headers: contentLength === undefined
      ? undefined
      : { "content-length": contentLength },
  });
}

function chunks(...items: Uint8Array[]): ReadableStream<Uint8Array> {
  let index = 0;
  return new ReadableStream({
    pull(controller) {
      if (index === items.length) controller.close();
      else controller.enqueue(items[index++]);
    },
  });
}

Deno.test("the shared fast-end fixture keeps its exact revision token", async () => {
  const fixture = await Deno.readFile(
    new URL("../../../../Contracts/v1/fixtures/fast-end.json", import.meta.url),
  );
  const input = request(chunks(fixture.subarray(0, 55), fixture.subarray(55)));
  const result = await readJsonBody(input);
  assert(result.ok);
  const value = result.value;
  assert(value && typeof value === "object" && "precondition" in value);
  assert(value.type === "fast.end");
  const precondition = value.precondition;
  assert(precondition && typeof precondition === "object");
  assert("revision" in precondition);
  assert(precondition.revision instanceof RawJsonNumber);
  assert(precondition.revision.lexeme === "4");
  assert(input.body?.locked === false);
});

Deno.test("a UTF-8 scalar and an Int64 token can span multiple chunks", async () => {
  const input = bytes('["😀",9223372036854775807]');
  const result = await readJsonBody(request(chunks(
    input.subarray(0, 3),
    new Uint8Array(0),
    input.subarray(3, 12),
    input.subarray(12),
  )));
  assert(result.ok && Array.isArray(result.value));
  assert(result.value[0] === "😀");
  assert(result.value[1] instanceof RawJsonNumber);
  assert(result.value[1].lexeme === "9223372036854775807");
});

Deno.test("the exact byte limit accepts whitespace and one additional byte returns 413", async () => {
  const padding = new Uint8Array(RAW_JSON_MAX_BYTES - 4).fill(0x20);
  const atLimit = await readJsonBody(request(chunks(bytes("null"), padding)));
  assert(atLimit.ok && atLimit.value === null);

  const overLimit = await readJsonBody(request(
    chunks(bytes("null"), padding, bytes(" ")),
    "4",
  ));
  assert(!overLimit.ok && overLimit.status === 413);
});

Deno.test("overflow stops further reads and denial survives rejected cancellation", async () => {
  let pulls = 0;
  let cancelled = false;
  const stream = new ReadableStream({
    pull(controller) {
      pulls += 1;
      controller.enqueue(new Uint8Array(RAW_JSON_MAX_BYTES + 1));
    },
    cancel() {
      cancelled = true;
      throw new Error("SYNTHETIC_CANCELLATION_CANARY");
    },
  }, { highWaterMark: 0 });
  const input = request(stream);
  const result = await readJsonBody(input);
  assert(JSON.stringify(result) === '{"ok":false,"status":413}');
  assert(cancelled && pulls === 1 && input.body?.locked === false);
});

Deno.test("ambiguous, malformed and unreadable bodies share a data-free 422 result", async () => {
  const broken = new ReadableStream({
    start(controller) {
      controller.error(new Error("SYNTHETIC_BODY_ERROR_CANARY"));
    },
  });
  const inputs = [
    request(null),
    request(""),
    request(chunks(bytes('{"x":1,'), bytes('"\\u0078":2}'))),
    request(chunks(new Uint8Array([0x22, 0xc0]), new Uint8Array([0xaf, 0x22]))),
    request('{"SYNTHETIC_INPUT_CANARY":'),
    request(broken),
  ];
  for (const input of inputs) {
    assert(
      JSON.stringify(await readJsonBody(input)) ===
        '{"ok":false,"status":422}',
    );
    assert(input.body === null || input.body.locked === false);
  }
});

Deno.test("locked or previously consumed bodies fail without taking another reader's lock", async () => {
  const input = request("true");
  const reader = input.body!.getReader();
  const locked = await readJsonBody(input);
  assert(!locked.ok && locked.status === 422 && input.body?.locked);
  reader.releaseLock();
  assert(await input.text() === "true");
  const used = await readJsonBody(input);
  assert(!used.ok && used.status === 422);
});
