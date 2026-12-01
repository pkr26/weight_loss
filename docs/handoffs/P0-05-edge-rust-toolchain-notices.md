# P0-05 Edge Rust toolchain source notices

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `0862d6eeb79351475185dd03de9bcaf7aef47e0a`.
The offline replay reproduced the report byte for byte. The tester
reacquired the official release assets, checked three raw Git commits
and 24 trees, corroborated all six source lines and checked three
representative LLVM witnesses directly. All 18 negative controls passed.
[Independent review](../../evidence/P0-05-edge-rust-toolchain-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-rust-toolchain-notices/independent-test.json)

The verifier checks the witness intervals against the pinned executable
text bounds. It validates seven package manifests and 11 exact notice
files. The archive contains five additional notice paths outside the six
witnessed library groups. The final revision checks the release receipt
and both checksum and signature files. Cryptographic verification of the
detached signature files remains open.
[Source release evidence and replay](../../evidence/P0-05-edge-rust-toolchain-notices/README.md)
· [Initial review](../../evidence/P0-05-edge-rust-toolchain-notices/initial-review.json)
· [Initial independent test](../../evidence/P0-05-edge-rust-toolchain-notices/initial-independent-test.json)

Compiler and vendored dependencies, full attribution and image notice
delivery remain open. The next eligible component checks the still
unattributed Rust vendored and alternate Cargo paths. There is no
application or persistence migration.
