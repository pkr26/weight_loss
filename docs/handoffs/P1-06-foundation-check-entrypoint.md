# P1-06 offline foundation check

`make foundation-check` runs the documented existing Swift, Python and Deno
foundation checks with pinned dependencies and OS-level network denial. It
validates the extracted JOSE cache against independently recorded provenance.
[Independent review](../../evidence/P1-06-foundation-check-entrypoint/independent-review.md)
and [testing](../../evidence/P1-06-foundation-check-entrypoint/independent-test.md)
passed, including tampered/missing inputs and failure propagation.

Python and Deno writes are restricted to scratch storage. Swift build paths
are redirected to scratch and networking is denied, but Swift filesystem writes
are not OS-confined; run only trusted repository code. This does not establish
CI, app UI/device, database integration, authorization, mutation or phase gates.
