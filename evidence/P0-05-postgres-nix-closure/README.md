# PostgreSQL image Nix store evidence

All 29 compressed layers matched their recorded sizes and SHA-256 digests.
The Nix SQLite database registers 6,677 store paths and 45,462 references.
The shipped namespace contains each registered path and Nix's `.links`
directory. There are 5,847 registered derivation files. The index records
the other 830 registered paths, with all 274 scanner paths and hashes
reconciled. The active profile reaches 245 paths, including 210 scanner
rows. [Image and database binding](binding.json) · [Store index](store-index.json)

The actual database contained 246 Ed25519 signatures on 151 registered
paths. Apple CryptoKit verified each signature under the published Supabase
and Nix keys. All ten controls changing a signed field or key were rejected.
Two independently published cache responses matched the image metadata on
the signed path, NAR hash, size, references and exact signature. The raw
responses and matching fields are retained.
[Signature checks](signature-verification.json) · [Publication comparison](publication-samples.json)

Layer 9 adds a timezonesets symlink in the registered PostgreSQL 17.6
store path. Layer 29 adds a pgsodium symlink in the registered
PostgreSQL-and-plugins path. Both entries were absent from the initial
Nix layer. Those final image trees differ from the initially copied
store paths. The verified signatures attest the metadata values in
the Nix database. Per-path NAR hash recomputation for the final image
remains outside this evidence. [Post-copy symlinks](binding.json)

The narrow basename scan found 13 notice files across seven active
store paths. The receipts record names and file hashes. Full licensing
for the PostgreSQL and Edge images, derivatives and separate OCI publisher
signatures remains open. [Notice candidates](notice-candidates.json)
