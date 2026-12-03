import { parseRawJson, RAW_JSON_MAX_BYTES } from "./raw_json.ts";
import type { RawJsonValue } from "./raw_json.ts";

export type JsonBodyResult =
  | { ok: true; value: RawJsonValue }
  | { ok: false; status: 413 | 422 };

/** Consume a fresh request body within the shared raw parser's byte limit. */
export async function readJsonBody(request: Request): Promise<JsonBodyResult> {
  if (!request.body || request.bodyUsed) return { ok: false, status: 422 };

  let reader: ReadableStreamDefaultReader<Uint8Array> | undefined;
  let complete = false;
  try {
    reader = request.body.getReader();
    const bytes = new Uint8Array(RAW_JSON_MAX_BYTES);
    let length = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        complete = true;
        return { ok: true, value: parseRawJson(bytes.subarray(0, length)) };
      }
      if (!(value instanceof Uint8Array)) return { ok: false, status: 422 };
      if (value.byteLength > bytes.byteLength - length) {
        return { ok: false, status: 413 };
      }
      bytes.set(value, length);
      length += value.byteLength;
    }
  } catch {
    return { ok: false, status: 422 };
  } finally {
    if (reader) {
      // A slow or rejecting upstream cancellation must not delay denial.
      if (!complete) void reader.cancel().catch(() => undefined);
      reader.releaseLock();
    }
  }
}
