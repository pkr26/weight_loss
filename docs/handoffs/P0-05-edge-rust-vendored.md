# P0-05 Edge Rust dependency source paths

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `e59feff0cc6427ec5eb47a0f78dee8a81afa6134`.
The offline replay and a run that fetched a missing crate both reproduced
the report byte for byte. The tester independently verified all nine
archive digests, the Rust library lock and both compiler configuration
excerpts. All 22 independent controls passed.
[Independent review](../../evidence/P0-05-edge-rust-vendored/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-rust-vendored/independent-test.json)

Eight package digests match the pinned Rust library lock. All 54 remapped
Rust paths have matching published source lines. All seven alternate
Cargo paths are absent in the two verified `compiler_builtins` archives.
The final revision preserves the exact numbered source that configures
an external runtime root and gates the native compiler call. The report
retains 19 notice paths and 14 distinct notice byte sequences.
[Report and replay](../../evidence/P0-05-edge-rust-vendored/README.md)
· [Initial review](../../evidence/P0-05-edge-rust-vendored/initial-review.json)
· [Initial independent test](../../evidence/P0-05-edge-rust-vendored/initial-independent-test.json)

The compiler runtime source root used for the shipped binary, complete
attribution and notice delivery in the image remain open. The next
eligible component checks compiler runtime correspondence using the
official ARM64 Rust distribution. There is no application or persistence
migration.
