# P2-01 protected local store bootstrap

Implement the first small ProductData component needed for real guest tracking:
a SwiftData store bootstrap in a protected, backup-excluded app-private
directory. Explicitly disable CloudKit and shared app-group storage, use Swift 6
isolation, and fail closed on unavailable protection, backup exclusion or
filesystem errors. Use a versioned schema and synthetic-only fixture model for
independent tests; do not connect real health data or claim product tracking
yet. Verify the actual directory, store and existing SQLite sidecars; describe
when later sidecars must be rechecked. Preserve prior data on errors and never
silently recreate a failed or unknown-version store.

Simulator file-protection attributes may be unavailable: test actual fail-closed
behavior and use an explicitly isolated test-only verifier seam for synthetic
persistence where needed, with no bypass in Release. Real iPhone lock, protection
and backup/restore remain deferred, not passed. Review and independently test
lightweight creation, synthetic persistence/reopen, no CloudKit, failure and
corruption/recovery behavior, protection verification and Release exclusion.
Atomic record/receipt/outbox implementation is a later component, and this
bootstrap must not claim that transaction invariant is already established.

Apple references: https://developer.apple.com/documentation/swiftdata/modelconfiguration/cloudkitdatabase-swift.struct/none
and https://developer.apple.com/documentation/swiftdata/modelcontext/save().
