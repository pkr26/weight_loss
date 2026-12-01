# P0-05 Edge V8 source notices

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `ccf82fd25232f268d125230416537caad9f4260c`.
The documented replay reproduced the report byte for byte. The tester
matched all 12 fresh provider responses and all nine notice files, rebuilt
29 Git trees with Git, confirmed all five gitlinks and independently
checked the six code witnesses. All 20 tampering controls passed.
[Independent review](../../evidence/P0-05-edge-v8-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-v8-notices/independent-test.json)

The archive preserves nine notices for the Rusty V8 wrapper, V8, ICU,
libc++, libc++abi and Abseil. The first revision accepted a changed wrapper
URL and allowed an amended manifest to substitute other evidence. The
corrected verifier pins the approved manifest before opening its referenced
evidence and includes all six source origins in the report.
[Source notice archive](../../evidence/P0-05-edge-v8-notices/README.md)
· [Initial review](../../evidence/P0-05-edge-v8-notices/initial-review.json)
· [Initial independent test](../../evidence/P0-05-edge-v8-notices/initial-independent-test.json)

The source files and family-level code witnesses leave complete static
attribution, image notice delivery and publisher signatures open. ICU data
membership, compiler runtimes and remaining nested dependencies still
require evidence. The next eligible component checks the crates.io source
archives and notice metadata for the positively witnessed Rust packages.
There is no app or persistence migration.
