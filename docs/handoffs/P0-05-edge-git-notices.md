# P0-05 Edge Cargo Git checkout notices

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `d60c0d79be099c8a23d7c64a0b6cd58e654aa7f9`.
The offline replay reproduced the report byte for byte. Fresh public Git
and raw file checks corroborated two commits, 105 Git trees and nine
file blobs. The tester also verified four Cargo manifests, two LLVM
source-line witnesses and 14 independent controls.
[Independent review](../../evidence/P0-05-edge-git-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-git-notices/independent-test.json)

The two exact `eszip` and `deno_core` checkout roots carry MIT notices.
The verified report binds one representative address interval and source
line for each checkout. The `deno_core` workspace manifests cover
`deno_core`, `deno_ops` and `serde_v8` as lock candidates. The latter two
have no separate code-linkage claim in this report. The final verifier
requires raw commit objects before calling the shared proof reader.
[Checkout packet and replay](../../evidence/P0-05-edge-git-notices/README.md)
· [Initial independent test](../../evidence/P0-05-edge-git-notices/initial-independent-test.json)

Full static membership, notice delivery in the image and publisher
signatures remain open. The next eligible component checks the source
and notices for the six witnessed Rust toolchain library groups. There
is no application or persistence migration.
