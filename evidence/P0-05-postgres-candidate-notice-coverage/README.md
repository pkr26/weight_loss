# PostgreSQL candidate source notice coverage

The verifier joined 41 active candidate owners to 39 verified source
paths and 75 notice files. It checked the five notice archives and
their members against pinned reports and paired independent verdicts.
The report links to the existing artifacts.
[Joined evidence](verification.json)
· [Candidate source coordinates](../P0-05-postgres-advertised-resolved-sources/README.md)

| Association | Candidate owners |
| --- | ---: |
| Newly verified fixed source | 27 |
| Shared fixed source with earlier notice evidence | 13 |
| NSS certificate extraction | 1 |

The NSS row keeps the declared certificate extraction input and verified
upstream source as separate paths. All 41 rows preserve their original
empty registered derivation fields. The notice coverage applies to the
candidate source evidence. Installed build, patch and linked dependency
attribution remain open.
[NSS extraction source](../P0-05-postgres-nss-source-notice/README.md)

The offline report SHA-256 is
`2e0cc99a1195e5255e2b1f86cd237e2f60fec6f6568ca3ff1c57c4c3748f7d55`.

```sh
python3 -I -B -S evidence/P0-05-postgres-candidate-notice-coverage/verify.py
```
