# P1-04 streaming JSON ingress

`P1-04-streaming-json-ingress` starts at `cd05680` under D046. The lead
implements the server-only request reader. Separate security review and
independent testing use the same final revision. P1-04 is a foundation
package with no standalone product requirement IDs.

Apply the existing D043 raw JSON rules and the provisional parser byte limit
when reading a request stream. Preserve raw bytes until parsing so split UTF-8,
equivalent member names and precise numbers have the same semantics as the
proposed `0.4.0` fixture profile. Count delivered bytes, including whitespace.
Return a data-free 413 result on overflow and 422 for invalid or unreadable
input. Release stream ownership and stop reading when the limit is exceeded.
The [raw JSON handoff](../handoffs/P1-04-backend-raw-json.md) documents the parser.
[HTTP contract](../data-and-sync.md#8-http-contracts)

Owned paths are the shared backend reader, its tests and README, this task,
handoff, evidence, status, backlog and generated implementation map. Verify
with the pinned Deno runtime offline. Cover the shared fixture, exact boundary,
overflow across chunks, malformed JSON, failed reads and cancellation. Review
the byte bound, failure privacy and parser reuse. Tests use synthetic streams
and records. There is no migration or data retention. Endpoint selection,
authorization and production proxy behavior remain separate integration work.
