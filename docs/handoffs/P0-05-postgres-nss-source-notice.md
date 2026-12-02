# P0-05 PostgreSQL NSS certificate candidate source and notice

Independent code review and testing approved
`8979d94b2053f15d9836a4fa66af7db762b4edef`. Both reproduced the report
and deterministic notice archive. The tester passed 84 focused checks.
[Independent review](../../evidence/P0-05-postgres-nss-source-notice/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-nss-source-notice/independent-test.json)

The verified upstream archive matched the signed 190,466,784-byte NAR.
The exact certificate file contains 1,466,226 bytes. The archive retains
the root `COPYING` file and the verbatim Mozilla Public License notice
from lines 2–4 of that certificate file. The source evidence applies to
the candidate recipe and leaves installed processing and build
attribution open.
[Verification report and notice archive](../../evidence/P0-05-postgres-nss-source-notice/README.md)

The final acquisition verifies the exact Mozilla repository and release
tag URL before following the codeload redirect. Its verifier accepts
the same bounded success routes. Earlier findings and verdicts remain
archived.
[Initial review](../../evidence/P0-05-postgres-nss-source-notice/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-nss-source-notice/initial-test.json)
