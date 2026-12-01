# P0-05 Edge compiler runtime correspondence

Compare the seven alternate Cargo source paths from the prior Rust
dependency report against the checksum-verified Rust 1.82.0 ARM64 GNU
standard library. Bind each path to its source line and relative
instruction interval in a unique object function and in the locked
Edge executable. Compare complete function bytes, allowing changes
only in ABI-defined immediate fields at recorded ELF relocation sites.
Keep the unmasked bytes, exact hashes, offsets, and changed words
traceable to both binaries.
[Prior path report](../../evidence/P0-05-edge-rust-vendored/README.md)
· [AArch64 ELF ABI](https://github.com/ARM-software/abi-aa/blob/main/aaelf64/aaelf64.rst)

Verify the pinned Rust tree and its LLVM submodule Git objects, the
candidate source paths and lines, and the compiler-rt license bytes.
Keep the historical compiler invocation, exact build root, relocation
target verification, complete image attribution and publisher signature
verification open. Obtain separate independent review and testing of
the same revision, including full report replay and changed-input controls.
