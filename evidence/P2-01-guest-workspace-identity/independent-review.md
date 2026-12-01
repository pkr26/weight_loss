# Independent security review: guest workspace identity

**Verdict: GREEN for the bounded, unintegrated identity component.** This is a source review, not independent test evidence or a statement that P2 or the application is complete. The independent tester must still assess the same frozen revision before this component is accepted.

## Reviewed revision

SHA-256:

- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestWorkspaceIdentityStore.swift`: `5d15e883f8c505224bceee3ee157dc84ae2cc57d52282cb29e9673e0e67ba55b`
- `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/GuestWorkspaceIdentityStoreTests.swift`: `56b4c90ef6ec1aaff59494120ba5ffc53f863af62d511149ea26166aaf539c78`
- `frontend/Packages/ProductData/GuestWorkspaceIdentity.md`: `b1d9a5d7a77d920c13522c0e4802384a649b8dfde9c4544b2dd9c36c837f839b`
- `frontend/Packages/ProductData/Package.swift`: `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446`
- `frontend/Packages/ProductCore/Sources/DomainTypes/Identifiers.swift`: `a637d8fb35097a642b91bec3c3563090ee7e363121d1cd016d4c72fbc326bfec`

## Findings

- `createFresh` requires an explicit caller decision and exclusive directory creation. `loadExisting` does not initialize a missing identity. Partial, unexpected, malformed and unsupported state fails closed; neither path silently overwrites an existing record. A committed rename followed by an error is reported as indeterminate, so an existing identity can be loaded rather than regenerated.
- The record contains two distinct domain types backed by independently generated UUIDv4 values; parsing checks canonical lowercase and UUID variant/version. It does not generate an account generation, authorization credential or health record. Errors are generic and the adapter contains no logging of identifiers.
- A private directory, lock and pending file are created exclusively; identity data is written after protection and backup-exclusion checks, flushed, and committed using exclusive rename with directory synchronization. Loading checks the expected layout, file types and link counts, and uses non-following opens. Advisory locking serializes cooperating processes after the lock exists. These are sandbox and cooperating-process controls, not a defense against a malicious process that can arbitrarily replace files inside the app's container.
- The directory, lock, pending file and committed record are checked for Complete protection and backup exclusion. The backup property is read using a fresh URL to avoid stale cached values. Test-root and protection/failure injection APIs are guarded by `#if DEBUG`; the normal iOS initializer uses the private Application Support location. A Release build and symbol check are reported by the implementer; the separate tester should verify this independently.
- The implementer reports 30/30 macOS and 32/32 iOS simulator tests, and a successful Release simulator build. The reviewer inspected source, test scope, hashes, and the ends of the implementation logs; this is not a substitute for the tester's independent run, especially actual cross-process contention and failures.

## Required integration and device limits

An absent identity directory cannot distinguish a clean installation from total loss or deletion. A future lifecycle coordinator must authorize `createFresh` only in a demonstrably appropriate new-workspace flow coordinated with the protected health database; a `loadExisting` failure must never authorize replacement. Recovery, account migration, deletion, and reset remain separate work; a workspace reset must preserve the per-install device identity unless a deliberate device-identity lifecycle says otherwise. This component is not connected to the product or real health records.

The protection and backup metadata checks do not prove behavior on a locked physical iPhone or the contents of a device backup. Physical lock/unlock and backup checks remain deferred, per the user's instruction. Simulator tests use synthetic values and a DEBUG-only verifier where the simulator cannot report the required protection metadata. The adapter deliberately fails closed when the platform checks are unavailable.

Useful platform references: [Apple file protection](https://developer.apple.com/documentation/foundation/fileprotectiontype/complete), [backup exclusion resource key](https://developer.apple.com/documentation/foundation/urlresourcekey/isexcludedfrombackupkey), and [URL resource-value caching](https://developer.apple.com/documentation/foundation/url/resourcevalues(forkeys:)).
