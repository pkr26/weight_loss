# P0-05 PostgreSQL Public Suffix List source notice

The exact Public Suffix List child recipe points to commit
`1ef6d3bc102c85d12e92be54ec0dad8ee990dd5f`. The archive request returned
HTTP 302 to the matching codeload commit and HTTP 200 for 300,948 gzip
bytes. The canonical root-stripped NAR matched the independently signed
SHA-256 and size of 1,464,920 bytes.
[Authenticated recipe](P0-05-postgres-dependency-source-recipes.md) ·
[Acquisition](../../evidence/P0-05-postgres-public-suffix-source-notice/acquisition.json)

The archive contains the exact 329,370-byte `public_suffix_list.dat`, its
203-byte inline license notice and the 16,727-byte root `LICENSE`. The
report binds those bytes to the candidate owner, whose registry deriver
remains empty. Installed provenance and linked terms remain open.
[Verification and notices](../../evidence/P0-05-postgres-public-suffix-source-notice/README.md) ·
[Upstream license](https://raw.githubusercontent.com/publicsuffix/list/1ef6d3bc102c85d12e92be54ec0dad8ee990dd5f/LICENSE)

The first acquisition left the transfer unconfirmed when curl reported
an empty redirect-location field for the final response. The corrected
acquisition preserves that field. Follow-up checks added a 1 MiB curl
limit for both requests and require regular bounded receipt files. The
original unconfirmed result and both independent findings remain in the
archive. [Initial transfer](../../evidence/P0-05-postgres-public-suffix-source-notice/initial-acquisition.json)

Independent code review and testing were green on
`07e79cd9bc60a94cef6c88c8719628441b74172f`. Both replayed the exact report
and archive and independently rebuilt the NAR. Independent testing passed
all 76 focused checks. [Final review](../../evidence/P0-05-postgres-public-suffix-source-notice/independent-review.json) ·
[Final test](../../evidence/P0-05-postgres-public-suffix-source-notice/independent-test.json) ·
[Initial review](../../evidence/P0-05-postgres-public-suffix-source-notice/initial-review.json) ·
[Initial test](../../evidence/P0-05-postgres-public-suffix-source-notice/initial-test.json)
