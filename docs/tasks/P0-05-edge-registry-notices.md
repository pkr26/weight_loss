# P0-05 Edge crates.io source archives and notices

Check every positively witnessed registry package version for the locked
ARM64 Edge executable. Bind the source inventory to the approved Edge
DWARF report and Cargo.lock digests. Match name, version and registry
checksum for all 430 positive rows. Verify the SHA-256 of the compressed
crate archive before opening any member. Preserve major, minor, patch,
prerelease and build-metadata version text as recorded.
[Reviewed registry witnesses](../handoffs/P0-05-edge-rust-linkage.md)
· [Cargo registry format](https://doc.rust-lang.org/cargo/reference/registry-index.html)
· [crates.io registry configuration](https://index.crates.io/config.json)

Read normalized `Cargo.toml` from each verified archive. Preserve the
declared expression and explicit `license-file` path as published. Capture
regular notice candidates found by filename and preserve their exact bytes
and digests. Keep publisher repository and VCS metadata as leads for
source notices outside the archive. Retain packages without candidate
bytes, missing inputs and unreadable entries explicitly.
[Cargo manifest license fields](https://doc.rust-lang.org/cargo/reference/manifest.html#the-license-and-license-file-fields)
· [Cargo 1.82 path normalization](https://github.com/rust-lang/cargo/blob/rust-1.82.0/src/cargo/util/toml/mod.rs#L2757-L2783)

Require separate independent review and testing on the same exact
revision. Replay the complete report, verify exact archived bytes and
compound or legacy declarations, and reject altered checksums, paths or
inventory. This component establishes the archived source contents for
positive registry witnesses. Complete static/dynamic membership, image
notice delivery and publisher signatures remain open.
