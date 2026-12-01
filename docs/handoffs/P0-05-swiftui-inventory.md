# P0-05 SwiftUI mutation inventory

Checksum-verified MutantKit 1.3.2 enumerated 66 candidates across the study app
wrapper and its two SwiftUI files with zero skipped. Six default operators
were enabled. Five produced candidates, with no return-value mutations.
[Frozen tool configuration](../../evidence/P0-05-swiftui-inventory/frozen-mutantkit.yml) · [Inventory](../../evidence/P0-05-swiftui-inventory/plan.json)

The reviewer verified input closure and hashes. The independent tester obtained
the same candidate IDs and source ranges. MutantKit materialized the known
End regression in an isolated copy. The generated build compiled, then failed
the expected assertion while showing the loaded largest-text Today screen.
[Independent review](../../evidence/P0-05-swiftui-inventory/independent-review.json) · [Independent test](../../evidence/P0-05-swiftui-inventory/independent-test.txt)

The remaining 65 native outcomes, pooled phase rate and approval are pending.
The checkout retained the original source. The pinned developer tool is stored
in the user-local cache without a global configuration change.
