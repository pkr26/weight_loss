# P2-01 V3 workspace read snapshot

The V3 repository now returns one protected snapshot of the current
workspace, its recorded revision and its latest rows in revision order.
An empty store has no recorded revision. Replaying a command preserves the
snapshot. The read holds the existing operation fence and verifies the owner
again before releasing data.
[V3 owner](../../frontend/Packages/ProductData/Sources/ProtectedLocalStore/FencedGuestRepositoryV3.swift)
· [Repository read](../../frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestLocalRepository.swift)

Independent code review and testing approved
`325ad7da552023037d21a69ee10b0dcb51fdffce`. Both ran against the same source
revision as the implementation check. All 90 ProductData host tests passed.
Eight separate worker processes exercised reopen, replay, rollback, uncertain
save recovery and the persisted reset fence.
[Implementation checks](../../evidence/P2-01-v3-workspace-read-snapshot/implementation-checks.json)
· [Independent code review](../../evidence/P2-01-v3-workspace-read-snapshot/independent-review.json)
· [Independent tests](../../evidence/P2-01-v3-workspace-read-snapshot/independent-test.json)

The component uses opaque synthetic records. There is no schema migration.
Durable health-data integration still requires the storage and recovery
acceptance in P2-01 and signed device verification.
