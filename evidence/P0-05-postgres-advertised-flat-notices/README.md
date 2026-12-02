# Notices from five advertised PostgreSQL flat source candidates

All five declared sources returned HTTP 200 and matched the locked flat
SHA-256. Three GitHub releases redirected once to the allowed GitHub
assets host. BusyBox and the GCC mirror responded directly. The
receipt preserves the origin, final host, byte count and digest for
each response.
[Download receipts](download-attempts.json) · [Source candidates](../P0-05-postgres-advertised-resolved-sources/README.md)

| Source | Candidate owner associations | Notices |
| --- | ---: | ---: |
| BusyBox 1.36.1 | 1 | 1 |
| GCC 14.3.0 | 3 | 5 |
| nghttp3 1.12.0 | 1 | 1 |
| ngtcp2 1.17.0 | 1 | 1 |
| OpenSSL 3.6.1 | 1 | 1 |

The deterministic notice archive includes the GCC runtime exception.
All nine files are regular, nonempty notice members and match the
retained source bytes. The verifier bounds the compressed snapshot,
expanded archive and selected notice bytes. Build attribution, patches
and linked dependency notices remain open.
[Verification report](verification.json) · [Notice files](source-notices.tar.gz)

The verifier replays offline with the five digest-named archive bodies
from the private acquisition cache. `acquire.py --archives` can acquire
the same source cohort to a new directory and produces a dated receipt.
The retained verification report SHA-256 is
`022262e350dd67d9d7b087ea90b31e38af53b415fccb9ffefc5738839aa735dc`.
The notice archive SHA-256 is
`e041984a7cee430eacb2337664e8f2b925a79abc3a7e3e9edd783641db36df4e`.

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-flat-notices/verify.py \
  --archives /path/to/archives --notices /path/to/new-notices.tar.gz
```
