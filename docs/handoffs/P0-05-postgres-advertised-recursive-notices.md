# P0-05 PostgreSQL notices for advertised recursive source candidates

Independent code review and testing approved
`f5195fd1e4ece2d01ccc1d3db067c48b02de1ab2`. Both reproduced the exact
report and notice archive. Testing passed 53 focused controls and
independently reconstructed all 20 source trees and 35 files.
[Independent review](../../evidence/P0-05-postgres-advertised-recursive-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-advertised-recursive-notices/independent-test.json)

All 20 recursive archives matched the locked Nix archive hashes and
sizes. The source recipes share the verified root-strip hook and exact
string-valued environment profile. The evidence records the initial
oneTBB 301 and the subsequent exact repository move and codeload
response. Build, patch and linked dependency attribution remain open.
[Verification report and replay](../../evidence/P0-05-postgres-advertised-recursive-notices/README.md)

The final verifier binds both acquisition receipts and checks TAR end
records before counting the matching tree. A later notice-only failure
preserves the already verified tree evidence. Earlier verdicts and
findings are archived.
[Initial review](../../evidence/P0-05-postgres-advertised-recursive-notices/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-advertised-recursive-notices/initial-test.json)
· [Interim review](../../evidence/P0-05-postgres-advertised-recursive-notices/interim-review.json)
· [Interim test](../../evidence/P0-05-postgres-advertised-recursive-notices/interim-test.json)
