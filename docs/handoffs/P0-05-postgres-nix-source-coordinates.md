# P0-05 PostgreSQL Nix source coordinates

Independent code review and testing were green on exact revision
`9289a8c5d2ceb17224e8ae196e197c6f8a66033f`. The replay reproduced the
report byte for byte. Independent testing passed all 106 controls and
matched the canonical Nix archive hash and size for all 5,847 derivation
files to the actual SQLite registry. The reviewer passed 34 negative
controls.
[Independent review](../../evidence/P0-05-postgres-nix-source-coordinates/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-nix-source-coordinates/independent-test.json)

All 274 Nix scanner owners remain visible. The 56 resolved rows lead to
51 fixed source recipes, including 23 flat-file and 28 recursive hashes.
Two retained wrappers lack a source declaration. The image omits 72
registered derivation files referenced by scanner owners, and 144 rows
lack a registered deriver. Every exact resolved source output is absent
from the Nix copy layer. The follow-up verifies the 23 flat source
archives and preserves their upstream notice files. A second follow-up
verifies the 28 recursive source trees. Complete license and
distribution review remains open. The cache survey located 25
descriptors covering 38 of the 72 owners with absent derivations.
[Report and replay](../../evidence/P0-05-postgres-nix-source-coordinates/README.md)
· [Flat source notices](P0-05-postgres-flat-source-notices.md)
· [Recursive source notices](P0-05-postgres-recursive-source-notices.md)
· [Missing derivation cache lookup](P0-05-postgres-missing-derivations.md)

Earlier checks found weak URL, package and hash validation and missed
uninspected recipe dependencies. The final verifier retains incomplete
records and rejects the malformed origin cases before assigning a fixed
source coordinate.
[Initial review](../../evidence/P0-05-postgres-nix-source-coordinates/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-nix-source-coordinates/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-nix-source-coordinates/second-review.json)
· [Second test](../../evidence/P0-05-postgres-nix-source-coordinates/second-test.json)
