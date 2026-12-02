# P0-05 PostgreSQL advertised recipes with direct dependencies resolved

Independent code review and testing approved
`99dca305abca1a6bf5cb8fa32bab3c6298082cb0`. Both reproduced the
report byte for byte. The tester independently rebuilt the exact image
and recipe corpus and passed 45 focused controls.
[Independent review](../../evidence/P0-05-postgres-advertised-resolved-sources/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-advertised-resolved-sources/independent-test.json)

The 6,090-recipe corpus preserved the 41 active candidate owners,
their empty registry derivations, 243 dependency links and 39 distinct
source paths. The report records 40 usable candidate associations for
38 fixed-source paths. Twenty-five paths are newly usable, with five
flat archives and 20 recursive trees. The NSS certificate data source
still lacks a supported fixed hash. The new candidates require source
byte, build and license evidence.
[Verification report and replay](../../evidence/P0-05-postgres-advertised-resolved-sources/README.md)

The final verifier checks every added recipe against its authenticated
bytes and preserves Boolean activity and image membership fields. The
earlier findings and verdicts remain archived.
[Initial review](../../evidence/P0-05-postgres-advertised-resolved-sources/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-advertised-resolved-sources/initial-test.json)
· [Interim review](../../evidence/P0-05-postgres-advertised-resolved-sources/interim-review.json)
