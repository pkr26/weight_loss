# P0-05 PostgreSQL Nix store provenance

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `3bb37c77740c54946e698770792bdc22d17607cd`.
They verified the exact Linux ARM64 image, all 29 layer digests, 6,677
registered Nix paths, 45,462 references and all 274 prior Nix scanner rows.
The active profile reaches 245 paths. The index retains the 830 registered
paths other than derivation files.
[Evidence](../../evidence/P0-05-postgres-nix-closure/README.md)
· [Review](../../evidence/P0-05-postgres-nix-closure/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-nix-closure/independent-test.json)

All 246 registered Ed25519 signatures verified across 151 paths. Both
published cache samples matched the signed metadata. Ten controls changed a
signed field or key and were rejected. The image added two store symlinks
after copying the Nix store, so the verified registered metadata alone
cannot establish the final per-path contents.
[Signature checks](../../evidence/P0-05-postgres-nix-closure/signature-verification.json)
· [Image binding](../../evidence/P0-05-postgres-nix-closure/binding.json)

The exact image contained 13 potential notice files across seven active
paths. The follow-up NAR replay established the initial and final
contents of all 830 registered non-derivation paths. Full package license
attribution, the separate Edge dependency checks, and OCI publisher
signature verification remain open.
[Notice candidates](../../evidence/P0-05-postgres-nix-closure/notice-candidates.json)
· [NAR replay](P0-05-postgres-nar-content.md)
· [Source coordinates](P0-05-postgres-nix-source-coordinates.md)
