# P1-02 local command metadata: independent test

**Verdict: GREEN for the bounded Foundation-only metadata component.** Tested by `/root/tester_resume`, separately from the implementer and reviewer, on November 30, 2026. Source was frozen into an isolated scratch package after the independent review; the tested source matched the reviewed hashes and remained identical to workspace source after testing.

The independently added [XCTest fixture](test-fixtures/IndependentLocalMetadataTests.swift) checked the exact six documented delivery scopes, `.localOnly` → `.prohibited`, all other scopes → `.requiresAdditionalChecks`, a guest command retaining typed workspace/command/device IDs and a negative timestamp without an account generation, equality/hash behavior, and `Sendable` conformance. The full Swift 6 package suite passed **30/30 tests**, including the three independent cases and the implementer's four cases. A separate clean generic iOS Simulator package build passed. Neither build emitted Swift warnings.

Three negative Swift 6 type-check probes failed for the intended reasons:

- [Swapped workspace and command IDs](test-fixtures/negative-swapped-ids.swift) were rejected as different nominal types; [compiler output](test-fixtures/swapped.log).
- [Assigning a new delivery scope](test-fixtures/negative-mutation.swift) was rejected because the property is immutable; [compiler output](test-fixtures/mutation.log).
- [Using a local WorkspaceID as a server AccountGeneration](test-fixtures/negative-generation.swift) was rejected; [compiler output](test-fixtures/generation.log).

A [positive strict-concurrency probe](test-fixtures/positive-concurrency.swift) passed Swift 6 complete concurrency checking while passing metadata through `Task.detached`.

Commands used from the scratch copy:

```sh
FAST_END_FIXTURE_DIRECTORY=/Users/tim/Desktop/zero/weight_loss/Contracts/v1/fixtures swift test --scratch-path /tmp/p1-local-command-independent/build
xcodebuild -scheme ProductCore -destination 'generic/platform=iOS Simulator' -derivedDataPath /tmp/p1-local-command-independent/iOS CODE_SIGNING_ALLOWED=NO clean build
swiftc -typecheck -swift-version 6 -strict-concurrency=complete -I /tmp/p1-local-command-independent/build/out/Products/Debug <probe.swift>
```

| Frozen file | SHA-256 |
| --- | --- |
| `frontend/Packages/ProductCore/Package.swift` | `45531d6345fb9eb7b6a5fd26ebea63505f3f986b462e138c75b0070a6568737b` |
| `Sources/DomainTypes/LocalCommandMetadata.swift` | `04be0f646760fb91252dbe0db402122cab0bbbe349db8b2cf9c8481cb297f234` |
| `Sources/DomainTypes/Identifiers.swift` | `a637d8fb35097a642b91bec3c3563090ee7e363121d1cd016d4c72fbc326bfec` |
| `Sources/DomainTypes/Instant.swift` | `2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f` |
| `Sources/DomainTypes/FastEndCommand.swift` | `d6ca9e6c5c2207bfcc81b44a970949b6db3d8fa8125a9b13b4dbd760741b4c90` |
| `Tests/DomainTypesTests/LocalCommandMetadataTests.swift` | `7009b5bb9799a93c9e8bfd9c75ea648aa59c33c939dff4c83ac8476fa27fc1c1` |

`requiresAdditionalChecks` is a classification, not actual account, consent or transmission approval. The component itself does not persist commands, create an outbox, transmit data, enforce authorization, or implement synchronization; those remain unverified. No physical-device or phase completion claim follows from these checks.
