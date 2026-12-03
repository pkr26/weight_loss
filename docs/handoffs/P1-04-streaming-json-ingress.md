# P1-04 streaming JSON ingress

The shared backend reader now enforces the provisional 512 KiB body limit
while consuming a `Request` stream. It counts delivered bytes, preserves raw
UTF-8 and number tokens for the existing parser, and returns status-only 413
or 422 failures. It cancels incomplete reads and releases the stream reader.
[Implementation](../../backend/supabase/functions/_shared/read_json_body.ts)
· [Test commands](../../backend/supabase/functions/_shared/README.md)

Implementation checks passed 13 tests on Deno 2.9.8. Independent SECURITY
review and testing both approved `b6f4f14350825f6b808095023c40146beca58f38`.
The tester reran the 13 tests from a clean detached checkout and passed five
additional synthetic stream cases. To replay the probe, place it beside the
checked out revision at `tree` and run `deno test --no-config --cached-only
--no-prompt --deny-net --deny-env --deny-read --deny-write independent_stream_test.ts`.
[Implementation checks](../../evidence/P1-04-streaming-json-ingress/implementation-checks.json)
· [Code review](../../evidence/P1-04-streaming-json-ingress/independent-review.json)
· [Independent test](../../evidence/P1-04-streaming-json-ingress/independent-test.json)
· [Probe](../../evidence/P1-04-streaming-json-ingress/independent_stream_test.ts)

There is no schema or data migration. A future gateway must call the reader
before body-consuming middleware and supply request deadlines, concurrency
limits and the safe HTTP response envelope. Actual session integration,
transactional authorization and gateway bypass checks remain open in P1-04.
The next bounded component can proceed under the phase sequence.
[Execution sequence](../phase-execution.md)
