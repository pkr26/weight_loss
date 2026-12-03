# P1-06 streaming JSON foundation check

The standard offline foundation command now runs the six streaming JSON
body tests alongside raw JSON parsing, signed identity and live-session
policy. The command selection guard requires all four files exactly once.
[Entrypoint](../../scripts/check_foundation.py)
· [Runtime prerequisites](../../scripts/README-foundation.md)

Separate code review and testing approved
`59c753b2afbda7b31a13531a22cba0197474ab22`. The pinned offline invocation
passed all 23 Deno tests. The independent tester removed the new suite from
the command in a disposable checkout and the guard rejected it. A deliberate
failure in the selected streaming suite caused the full command to exit 1.
[Implementation checks](../../evidence/P1-06-streaming-json-foundation-check/implementation-checks.json)
· [Code review](../../evidence/P1-06-streaming-json-foundation-check/independent-review.json)
· [Independent test](../../evidence/P1-06-streaming-json-foundation-check/independent-test.json)

There is no data migration. Full CI, database integration and the P1
mutation report remain open.
