# P0-05 PostgreSQL NSS certificate source candidate trace

Independent code review and testing approved
`fa51bedea55e49f9439ed6676e98fe3cb3513a11`. Both reproduced the locked
image trace and six archived response bodies. Testing passed 46 controls.
[Independent review](../../evidence/P0-05-postgres-nss-source-trace/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-nss-source-trace/independent-test.json)

The trace verified the four parent declarations and both selected
`out` inputs. The extraction recipe copies the NSS certificate file
from the named source. Both source paths are absent from the original
image. NixOS returned the source recipe descriptor and a recursive
output descriptor. The latter advertises a separate recipe hint.
Both Supabase requests returned HTTP 404. Source authentication remains
open.
[Trace and raw receipts](../../evidence/P0-05-postgres-nss-source-trace/README.md)

The final scope check binds the earlier candidate's output declaration
and extraction platform to the authenticated raw recipe terms. The
earlier findings and verdicts remain archived.
[Initial review](../../evidence/P0-05-postgres-nss-source-trace/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-nss-source-trace/initial-test.json)
