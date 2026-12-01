# P0-05 Rust dependency source paths in the locked Edge image

Account for 54 previously unattributed `/rust/deps` paths and seven
paths from the alternate Cargo registry root. Verify the Rust 1.82.0
library lock inside the official source archive and against its pinned
Git tree. Check eight Rust library package versions against that lock
and the published sparse registry checksums. Verify the ninth source
archive against its own published index entry. Preserve the path origins.
[Prior unexplained paths](../handoffs/P0-05-edge-rust-linkage.md)
· [Rust source release proof](../handoffs/P0-05-edge-rust-toolchain-notices.md)
· [Pinned library lock](https://github.com/rust-lang/rust/blob/f6e511eec7342f59a25f7c0534f1dbea00d01b14/library/Cargo.lock)

Compare each recorded source path and line with its checksum-verified
package and require a positive executable text interval. Preserve all
unresolved paths. Capture the pinned bootstrap remapping source and
the `compiler_builtins` code that configures the external runtime root.
Retain package notice bytes and the lock checksum matches without
merging paths that use the same package version.
[Pinned bootstrap remap implementation](https://github.com/rust-lang/rust/blob/f6e511eec7342f59a25f7c0534f1dbea00d01b14/src/bootstrap/src/core/builder.rs#L1899-L1915)
· [Cargo registry checksum](https://doc.rust-lang.org/cargo/reference/registry-index.html)

Obtain separate independent review and testing on the same exact
revision. Replay the whole report and reject altered input bytes, lock
bindings or intervals. The exact native compiler runtime source, complete
attribution and image notice delivery remain open.
