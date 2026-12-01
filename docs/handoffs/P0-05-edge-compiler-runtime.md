# P0-05 Edge compiler runtime correspondence

Code reviewer `/root/execution_review` and tester `/root/native_audit`
independently passed exact revision `33af07cac9d9c36f96c8ea27eb04bf4819d18e5f`.
The initial review and test caught ambiguous linked names, DWARF section
bindings that survived the end of their sequence, and a scaled relocation
mask that permitted an extra immediate bit. All three regression controls
and the other independent tests passed after correction.
[Initial review](../../evidence/P0-05-edge-compiler-runtime/initial-review.json)
· [Initial test](../../evidence/P0-05-edge-compiler-runtime/initial-independent-test.json)
· [Final review](../../evidence/P0-05-edge-compiler-runtime/independent-review.json)
· [Final test](../../evidence/P0-05-edge-compiler-runtime/independent-test.json)

The official Rust ARM64 GNU archive reproduced seven exact DWARF path,
line and relative instruction ranges from the locked ELF. One function
matched byte for byte. The other five differed in 14 instruction words
within documented relocation fields. The offline replay produced an
identical report. The source packet binds the Rust release's LLVM gitlink
to nine candidate source and notice files.
[Evidence and replay](../../evidence/P0-05-edge-compiler-runtime/README.md)

The subsequent target audit resolved all 14 static relocation values.
The historical build root and invocation, complete dependency
attribution, image notice delivery and publisher signature checks
remain open.
[Static relocation targets](P0-05-edge-relocation-values.md)
