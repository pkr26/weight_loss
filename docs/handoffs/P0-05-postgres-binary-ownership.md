# P0-05 PostgreSQL generic ELF scanner ownership

Independent code review and testing were green on exact revision
`e2b0615dc1ef218db20719b3bbd7a0a039878bd7`. The full report replayed
byte for byte. Independent testing passed all 62 controls and checked
each file directly in the locked image. Both reviewers matched the
eight owners against the actual Nix registry in the selected layer.
[Independent review](../../evidence/P0-05-postgres-binary-ownership/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-binary-ownership/independent-test.json)

Seven generic scanner rows map to eight regular ARM64 files and eight
registered active Nix owners. The shared Kerberos `1.22.1` scanner row
retains both binary hashes, owner IDs and NAR values. The report records
the Bash patch-version and older Kerberos naming differences. The
PostgreSQL owner retains the two NAR hashes and the later symlink outside
its executable path. The follow-up binds the PostgreSQL server source
notice to the registered derivation. Complete attribution remains open.
[Report and replay](../../evidence/P0-05-postgres-binary-ownership/README.md)
· [PostgreSQL server source notice](P0-05-postgres-server-source-notice.md)

Earlier checks found malformed ELF load ranges and disagreements
between scanner location, package and registry evidence. The final code
checks the executable segments, complete Nix package qualifiers and
primary SQLite location. The initial failures remain recorded.
[Initial review](../../evidence/P0-05-postgres-binary-ownership/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-binary-ownership/initial-test.json)
· [Second review](../../evidence/P0-05-postgres-binary-ownership/second-review.json)
· [Second test](../../evidence/P0-05-postgres-binary-ownership/second-test.json)
