# Notices from twenty advertised PostgreSQL recursive source candidates

All 20 declared source archives returned HTTP 200 and matched their
locked recursive Nix archive hashes. The 20 authenticated recipes use a
string-valued Nix environment and a pinned Bash and startup script
pair. The verifier checks the shared environment, archive coordinates
and exact root-strip hook, then rebuilds the canonical Nix archive from
the compressed response bytes.
[Verification report](verification.json) · [Acquisition receipts](download-attempts.json)
· [Candidate source trace](../P0-05-postgres-advertised-resolved-sources/README.md)

Nineteen archives reached GitHub's codeload host in one hop. The
oneTBB request first returned HTTP 301 to its repository at UXL
Foundation, then reached codeload. The initial lookup retains that
301. The verifier admits the exact renamed URL for this source.
[Initial acquisition](initial-download-attempts.json)
· [Canonical oneTBB release](https://github.com/uxlfoundation/oneTBB/releases/tag/v2022.3.0)

The notice archive contains 35 exact files across 20 candidate owners.
The verifier checks both acquisition receipts and bounds the snapshots,
archive expansion and notice reads. It retains a matched Nix archive
hash if a later notice read fails.
The report SHA-256 is
`6e38930c355ddc221b1f89da8f0bfd785cf41d4fc341a16b4e511c85c00899e5`.
The notice archive SHA-256 is
`4571bdc3ae309919e42a6de5f6f46974e3238a8c5c9be5e68c4f15915912f144`.
Build, patch and linked dependency attribution remain open.
[Deterministic notice archive](source-notices.tar.gz)

Replay with the retained digest-verified compressed source bodies.

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-recursive-notices/verify.py \
  --archives /path/to/archives --notices /path/to/new-notices.tar.gz
```
