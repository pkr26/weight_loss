# P1-06 ProductData offline check integration: independent test

**Verdict: GREEN for the reviewed local check integration.** It remains a host-only foundation check, not a phase, physical-device, production-security, database-integration or clinical gate. All ProductData data in this run was synthetic.

The independent tester ran the reviewed script on macOS with Xcode 27.2 / Apple Swift 6.4.2 and the pinned local Deno dependency cache. Exact reviewed hashes before and after testing:

| File | SHA-256 |
| --- | --- |
| `scripts/check_foundation.py` | `b5da3deda3a66439e38ca4ded188c98c7004c91a99ddb6a055e9760ce0ba57c9` |
| `scripts/tests/test_check_foundation.py` | `b0d4616abd5281dc96c00a11bda4ab09401832900a3ed5546b24aef93de4bed5` |
| `scripts/README-foundation.md` | `660b127aa18b27b4470537ef990501cd4f242ad22f10db2e045a0ffb6eb0baea` |
| `frontend/Packages/ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |
| `frontend/Packages/ProductCore/Package.swift` | `45531d6345fb9eb7b6a5fd26ebea63505f3f986b462e138c75b0070a6568737b` |
| `Makefile` | `11e50b6b176411fb9551eb44005b70633508c50e6fd5ab64e440159575e1d554` |

The real `python3 -I -B scripts/check_foundation.py` run returned **0**, running all eight groups in order: plan structure, 17 contract fixtures, 45 contract-negative tests, 14 entrypoint guards, 27 ProductCore tests, 3 ProductDesign tests, **30 ProductData tests**, and 17 Deno backend tests. The previously existing groups still ran and passed. [Real output](independent-fixtures/real.log)

An independently written failure fixture was added only to a disposable repository copy. Its checks confirmed three distinct fixture roots, common ownership by the invoking user, private directory permissions, and placement under a separately created per-user temporary parent. It then intentionally failed exactly one ProductData test. The actual runner returned **1**, reported `FAIL: ProductData`, and did not run the later Deno group. Both its general scratch root and separate fixture root were absent after the command and child tests exited. The disposable repository copy was removed. The fixture parent observed in the separate successful run was also absent afterward. [Failure output](independent-fixtures/injected-failure.log), [orchestration and cleanup results](independent-fixtures/probes.log), [success cleanup](independent-fixtures/real-cleanup.log)

Five separately altered manifests in the disposable copy tested changed and extra local ProductData dependencies, an outside-root dependency, a remote dependency, and a transitive ProductCore dependency. All five returned **2 before any suite ran**. The unmodified permitted ProductData-to-ProductCore graph succeeded in the real run. Separate real invocations with a missing Deno binary and missing Xcode directory returned **2** before suites. [Dependency probe results](independent-fixtures/probes.log), [missing Deno](independent-fixtures/missing-deno.log), [missing Xcode](independent-fixtures/missing-xcode.log)

Independent mocked checks exercised each of the eight groups as the first failure, confirmed subsequent groups did not run, checked the success ordering, and verified stripped environment secrets and offline flags. Direct macOS sandbox probes showed loopback network access denied in both profiles. The restricted profile denied an outside-scratch write; the Swift profile permitted that test-owned write while still denying network, confirming the documented limitation that Swift subprocess writes are **not** OS-confined. [Group mocks](independent-fixtures/group-mocks.log), [restricted sandbox](independent-fixtures/sandbox.log), [Swift profile](independent-fixtures/swift-scope.log)

The 80-file pinned JOSE package tree in the caller's cache had the same SHA-256 before and after these tests: `ef9938dfaf7909e3ea0f7477c66e8aced6cb00e3a187fc93ac42453b37fc1013`. This checks that package subtree, not every possible cache or host filesystem write. The SwiftData framework emitted a synthetic SQLite path during its deliberate read-only save failure; no framework-log-redaction claim follows. [Before](independent-fixtures/cache-before.log), [after](independent-fixtures/cache-after.log)

The initial independent mock used an outdated `getconf` response and the first failure fixture incorrectly assumed fixture roots were inside `TMPDIR`; those were harness errors, not product findings. Their outputs are retained as [initial mock failure](independent-fixtures/group-mocks-initial-failed.log) and [initial injected failure](independent-fixtures/injected-failure-initial-harness-error.log). Both harnesses were corrected and rerun; the final failure test reported exactly the one intended assertion.

The independent harnesses are [failure and dependency orchestration](independent-fixtures/foundation_probe.py), [injected Swift failure](independent-fixtures/foundation_injected_failure.swift), and [group mocks](independent-fixtures/foundation_independent_groups.py). They use synthetic, task-owned files; update the recorded source/scratch paths before reproduction. No external network connection, existing user test directory, real health data or physical iPhone was used.
