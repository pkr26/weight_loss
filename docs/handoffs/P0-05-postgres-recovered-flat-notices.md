# P0-05 PostgreSQL notices from recovered flat sources

Independent code review and testing were green on
`64ff80dc9ff04e1a96635e77e5238c16cddc609b`. Both reproduced the report
and notice archive byte for byte. The reviewer passed 20 controls. The
tester passed 66 controls and independently verified all 19 source
bodies and all 35 notices.
[Independent review](../../evidence/P0-05-postgres-recovered-flat-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-recovered-flat-notices/independent-test.json)

All 19 sources returned HTTP 200 and matched their locked flat hashes.
The 28 source associations cover 27 package owners. The notice archive
includes the two IANA `LICENSE` files, three SQLite public-domain
excerpts, the libpsl Chromium notice and ten util-linux license files.
The libpsl check also validates the exact Lzip member and its CRC32.
Patched-package and linked dependency terms remain open.
[Verification and replay](../../evidence/P0-05-postgres-recovered-flat-notices/README.md)
· [Resolved source coordinates](P0-05-postgres-resolved-cache-sources.md)

The final verifier applies the reviewed origin grammar, rejects repeated
scope paths and validates all notice paths before retaining any outputs
for a source. A supplemental collision leaves the affected source
unresolved and preserves the other results. Earlier verdicts remain
archived.
[Initial review](../../evidence/P0-05-postgres-recovered-flat-notices/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-recovered-flat-notices/initial-test.json)
