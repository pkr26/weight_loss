# P0-05 Edge Rust source witnesses

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `5ce0ae021da91d9acaade7fef9e452e717f7a56a`.
The independent replay reproduced the full report byte for byte. Four
repository regression tests, nine shell controls, five changed-input
checks and three Clang DWARF fixtures passed. Xcode independently confirmed
six representative source lines and executable intervals.
[Independent review](../../evidence/P0-05-edge-rust-linkage/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-rust-linkage/independent-test.json)

The scanner rebinds the executable and its debug companion to the locked
ARM64 Edge image. It reads 28,143 DWARF compilation units and retains
positive line intervals within file-backed executable text. The result
links source paths to 430 crates.io name and version pairs, three Git
repositories, six Rust toolchain library groups and 197 tracked workspace
paths. It preserves 383 lock entries without witnesses and 1,950
unattributed paths.
[Scanner and replay](../../evidence/P0-05-edge-rust-linkage/README.md)
· [Full report](../../evidence/P0-05-edge-rust-linkage/witnesses.json.gz)

The initial review and test reproduced incorrect relative DWARF 5 path
resolution and replay failure handling. The corrected path resolver
produced the same report for the locked image. The replay checks both wheel
digests and passes the corresponding physical paths individually to
isolated Python. The earlier findings and reproductions remain available.
[Initial findings](../../evidence/P0-05-edge-rust-linkage/initial-review.json)
· [Replay re-review](../../evidence/P0-05-edge-rust-linkage/replay-review-4943840.json)
· [Relative path control](../../evidence/P0-05-edge-rust-linkage/replay-independent-9f7e8b3.json)
· [Path separator control](../../evidence/P0-05-edge-rust-linkage/replay-independent-c0bc5d5.json)

The Git matches identify checkout repositories and commit prefixes. The
workspace matches include vendored paths. There are 1,886 unresolved
relative paths across V8, third-party and generated sources. The registry
checksums are lock metadata. Full archive correspondence, remaining source
and notice attribution, runtime loading and OCI publisher signature
verification remain open. The next eligible component is native V8 archive
correspondence against the locked Edge executable. This evidence component
has no application or persistence migration.
