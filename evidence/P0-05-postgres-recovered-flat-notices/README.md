# PostgreSQL notices from recovered flat sources

All 19 newly reachable flat source archives returned HTTP 200 and
matched the locked SHA-256. The receipts cover 28 associations across
27 package owners, including both IANA time-zone archives. GNU mirror
coordinates use the publisher's HTTPS archive. The libxslt coordinate
uses GNOME's published HTTPS archive. The receipts retain the requested
URLs, redirect counts and final hosts.
[Verification report](verification.json)
· [Download observations](download-attempts.json)
· [Resolved coordinates](../P0-05-postgres-resolved-cache-sources/README.md)

The deterministic archive retains 35 selected notices. It includes ten
util-linux `Documentation/licenses` files and the libpsl Chromium
notice. The three SQLite excerpts preserve six exact lines per original
with the enclosing source hash and line range. The libpsl Lzip decoder
checks the header, dictionary bound, LZMA end marker, CRC32 and both
lengths. The curl and libssh2 release archives each supplied `COPYING`.
Patched-package terms, additional dependency attribution and complete
distribution notices remain open.
[Notice archive](source-notices.tar.gz)
· [Lzip member layout](https://lzip.nongnu.org/lzip_talk_ghm_2019.pdf#page=6)
· [SQLite public-domain statement](https://sqlite.org/copyright.html)
· [IANA time-zone release source](https://www.iana.org/time-zones/tz-link)

Replay with the retained archive cache containing one file per locked
SHA-256. Choose an unused output path.

```sh
scope=evidence/P0-05-postgres-recovered-flat-notices
python3 -I -B -S "$scope/verify.py" --archives "$postgres_flat_source_cache" \
  --notices "$postgres_notice_output"
```
