# P2-01 guest workspace identity: independent test

**Verdict: GREEN for the reviewed identity-store component within the limits below.** This is not a P2 phase or application release verdict. The app still needs a lifecycle decision that authorizes fresh creation only for a genuinely new workspace; total sandbox loss cannot be distinguished from first installation by this store alone. Physical iPhone protection and lifecycle tests remain deferred.

The independent tester used Xcode 27.2 (27B52), Swift 6.4.2, and a new iPhone 17e simulator on iOS 27.2. Reviewed source and package were copied into a sibling scratch package. These source hashes matched before testing and afterward:

| File | SHA-256 |
| --- | --- |
| `ProductData/Sources/ProtectedLocalStore/GuestWorkspaceIdentityStore.swift` | `5d15e883f8c505224bceee3ee157dc84ae2cc57d52282cb29e9673e0e67ba55b` |
| `ProductData/Tests/ProtectedLocalStoreTests/GuestWorkspaceIdentityStoreTests.swift` | `56b4c90ef6ec1aaff59494120ba5ffc53f863af62d511149ea26166aaf539c78` |
| `ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |
| `ProductCore/Sources/DomainTypes/Identifiers.swift` | `a637d8fb35097a642b91bec3c3563090ee7e363121d1cd016d4c72fbc326bfec` |

The fresh iOS simulator package run passed **44/44** tests, including **12 independent cases**. They cover UUIDv4 generation, explicit first creation, stable loading, absent or partially missing identity, corrupt and unknown versions, byte preservation, refusal of symlinks and hard links, a fresh URL after backup-exclusion changes, failure after each pre-commit stage, and recovery after injected post-rename and post-directory-sync indeterminate results. The pending file, lock and directory belonged to the process user, denied group/other permissions, and reported backup exclusion; the pending file was empty at the injected point before the first write. [iOS result summary](ios-summary.json)

The host package run passed **40 tests with one simulator-only test skipped**; the subsequent independent-only run passed **11 tests with one simulator-only test skipped** after adding the pending-file check. [Full host output](host-full.log), [independent host output](host-independent.log)

Separate simulator worker processes exercised a synthetic fixture. One process held the create lock while a second load returned `busy` and a competing create rejected the existing destination. After the first process completed, two fresh processes loaded exactly the same identifiers. A second creator was terminated by SIGKILL with its pending file present; fresh load/create attempts rejected that partial state and preserved file bytes. A third creator reported injected post-directory-sync `indeterminate`; two fresh processes loaded the same resulting identifiers and the file hashes were unchanged. [Process output](process.log)

In the simulator, real file-protection attributes for the synthetic directory, lock and pending file were observed as `nil`; the real platform verifier failed closed in the implementation-authored simulator case. The successful synthetic cases deliberately substitute a DEBUG-only protection check. Backup resource values are hints; these results do not prove encrypted-at-rest behavior, actual backup archive contents, locked-device availability, or protection on a physical iPhone. A real filesystem `fsync` failure, physical power loss and user data recovery were not tested; failure stages are injected.

A clean Release simulator build succeeded. The production `GuestWorkspaceIdentityStore()` initializer and `createFresh`/`loadExisting` methods type-checked against its Release module. Separate negative compilations showed that the injected synthetic initializer and `GuestIdentityFailurePoint` are unavailable in Release. [Initializer compiler output](release-seam-probe.log), [failure-point compiler output](release-failurepoint.log)

The security review bounds filesystem serialization and path-attribute checks to cooperating processes inside the app-private sandbox; this test does not claim resistance to an actor able to replace files inside that container. No real health data, account, credential, consent or network flow was tested. The independently created simulator was shut down, deleted and confirmed absent after worker and test processes exited; task-owned host fixture roots were removed after their processes exited.

Reproduction harnesses: [independent Swift tests](IndependentGuestIdentityTests.swift), [simulator worker](GuestIdentityWorker.swift), [worker orchestration](run_guest_workers.py), and [Release probe](GuestReleaseProbe.swift). The orchestration script records the simulator ID and temporary scratch worker path used in this run; substitute new isolated values before rerunning.
