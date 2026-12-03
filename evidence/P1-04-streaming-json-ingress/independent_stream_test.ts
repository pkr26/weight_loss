import { readJsonBody } from "./tree/backend/supabase/functions/_shared/read_json_body.ts";
import { RawJsonNumber } from "./tree/backend/supabase/functions/_shared/raw_json.ts";

const limit = 512 * 1024;
const encoder = new TextEncoder();
const bytes = (text: string) => encoder.encode(text);

function assert(condition: unknown, message: string): asserts condition {
  if (!condition) throw new Error(message);
}

function makeRequest(
  stream: ReadableStream<Uint8Array>,
  headers?: HeadersInit,
): Request {
  return new Request("http://localhost/synthetic-ingress", {
    method: "POST",
    body: stream,
    headers,
  });
}

function streamChunks(chunks: Uint8Array[]): ReadableStream<Uint8Array> {
  let index = 0;
  return new ReadableStream({
    pull(controller) {
      if (index === chunks.length) controller.close();
      else controller.enqueue(chunks[index++]);
    },
  }, { highWaterMark: 0 });
}

Deno.test("over-limit denial settles and releases the lock while upstream cancellation is pending", async () => {
  const padding = new Uint8Array(limit - 4).fill(0x20);
  let pulls = 0;
  let cancelCalls = 0;
  let cancellationCompleted = false;
  const cancellation = Promise.withResolvers<void>();
  const stream = new ReadableStream<Uint8Array>({
    pull(controller) {
      switch (++pulls) {
        case 1:
          controller.enqueue(bytes("null"));
          break;
        case 2:
          controller.enqueue(padding);
          break;
        case 3:
          controller.enqueue(bytes(" "));
          break;
        default:
          controller.error(new Error("unexpected additional pull"));
      }
    },
    async cancel() {
      cancelCalls++;
      await cancellation.promise;
      cancellationCompleted = true;
    },
  }, { highWaterMark: 0 });
  const request = makeRequest(stream, { "content-length": "4" });
  let timeout: ReturnType<typeof setTimeout> | undefined;
  try {
    const result = await Promise.race([
      readJsonBody(request),
      new Promise<never>((_resolve, reject) => {
        timeout = setTimeout(
          () => reject(new Error("reader awaited cancellation")),
          500,
        );
      }),
    ]);
    assert(
      JSON.stringify(result) === '{"ok":false,"status":413}',
      "expected generic 413",
    );
    assert(
      !cancellationCompleted && cancelCalls === 1,
      "cancel must start once and stay pending",
    );
    assert(pulls === 3 && !stream.locked, "extra pull or unreleased lock");
  } finally {
    clearTimeout(timeout);
    cancellation.resolve();
    await cancellation.promise;
  }
});

Deno.test("a complete JSON prefix is rejected if the next stream read fails", async () => {
  let pulls = 0;
  const stream = new ReadableStream<Uint8Array>({
    pull(controller) {
      if (++pulls === 1) controller.enqueue(bytes("true"));
      else controller.error(new Error("SYNTHETIC_STREAM_FAILURE_CANARY"));
    },
  }, { highWaterMark: 0 });
  const request = makeRequest(stream);
  const result = await readJsonBody(request);
  assert(
    JSON.stringify(result) === '{"ok":false,"status":422}',
    "expected data-free 422",
  );
  assert(
    pulls === 2 && request.bodyUsed && !stream.locked,
    "expected EOF check and lock release",
  );
});

Deno.test("a strongly multibyte body uses actual byte lengths and the Uint8Array view bounds", async () => {
  const scalar = "é";
  const text = scalar.repeat((limit - 2) / 2);
  const payload = bytes('"' + text + '"');
  assert(payload.byteLength === limit, "fixture must be exactly 512 KiB");
  const backing = new Uint8Array(limit + 50).fill(0xff);
  backing.set(payload, 17);
  const view = backing.subarray(17, 17 + limit);
  const misleadingHeader = { "content-length": String(limit + 10000) };
  const request = makeRequest(
    streamChunks([view.subarray(0, 2), view.subarray(2)]),
    misleadingHeader,
  );
  const result = await readJsonBody(request);
  assert(
    result.ok && result.value === text,
    "preserve scalar bytes across reads and respect view offset",
  );
  const overLimit = await readJsonBody(
    makeRequest(streamChunks([view, bytes(" ")])),
  );
  assert(
    JSON.stringify(overLimit) === '{"ok":false,"status":413}',
    "count bytes rather than UTF-16 code units",
  );
});

Deno.test("consumed prefix cannot be discarded to reparse an otherwise valid suffix", async () => {
  const stream = streamChunks([
    bytes("SYNTHETIC_DISTURBED_PREFIX"),
    bytes('"valid"'),
  ]);
  const request = makeRequest(stream);
  const existingReader = stream.getReader();
  const consumed = await existingReader.read();
  assert(!consumed.done, "require a disturbed but readable stream");
  existingReader.releaseLock();
  assert(request.bodyUsed && !stream.locked, "require used and unlocked body");
  const result = await readJsonBody(request);
  assert(
    JSON.stringify(result) === '{"ok":false,"status":422}',
    "must reject partial reuse",
  );
  const suffixReader = stream.getReader();
  try {
    const suffix = await suffixReader.read();
    assert(
      !suffix.done && new TextDecoder().decode(suffix.value) === '"valid"',
      "adapter consumed the suffix",
    );
    assert((await suffixReader.read()).done, "suffix finished");
  } finally {
    suffixReader.releaseLock();
  }
});

Deno.test("a reused chunk backing store cannot rewrite preceding data", async () => {
  const buffer = new Uint8Array(2);
  const parts = ["[1", ",2", ",3", "] "];
  let index = 0;
  const stream = new ReadableStream<Uint8Array>({
    pull(controller) {
      if (index === parts.length) {
        controller.close();
        return;
      }
      buffer.set(bytes(parts[index++]));
      controller.enqueue(buffer);
    },
  }, { highWaterMark: 0 });
  const result = await readJsonBody(makeRequest(stream));
  assert(result.ok && Array.isArray(result.value), "expected a parsed array");
  const actual = result.value.map((item) =>
    item instanceof RawJsonNumber && item.lexeme
  );
  assert(
    JSON.stringify(actual) === '["1","2","3"]',
    "expected all original bytes",
  );
});
