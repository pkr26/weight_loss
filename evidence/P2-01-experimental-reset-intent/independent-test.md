# Independent test: experimental local reset-intent journal

**Verdict: GREEN for the bounded, experimental journal only.** Security review preceded these tests. This journal is not an erasure fence: it does not block repository access, delete data, authorize recovery cleanup, rotate a server generation, or complete a reset. Physical-device protection, backup/restore and all erasure and phase gates remain open.

## Reviewed revision

The following SHA-256 hashes matched before and after independent tests:

| File | SHA-256 |
| --- | --- |
| `ExperimentalResetIntentJournal.swift` | `6a26369fba5a4a4b6617f80b25a184cd8583994cb6da61a459cd3fd84cc107f3` |
| `ExperimentalResetIntentJournalTests.swift` | `d1fd8064a94bcb4f55df7d2d43b274611da06dfdd1241f67a49e1acc3bdc8e0c` |
| `ExperimentalResetIntentJournal.md` | `514ed3fe49ab0cb5dd2ea1746ca555791fe6d8d793bcec2a3f1b4bb0022fe0ef` |
| `ProductData/Package.swift` | `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446` |

ProductData and ProductCore were copied to an isolated test workspace. Its package manifest added independent worker targets only; product files remained unchanged. Commands used `swift test` on macOS and `xcodebuild -scheme ProductData-Package -destination 'platform=iOS Simulator,id=<dedicated simulator>' -parallel-testing-enabled NO CODE_SIGNING_ALLOWED=NO test` on an iPhone 17e iOS 27.2 simulator. Full regression results were **67/67 host** and **71/71 simulator**. The iOS simulator Release library built successfully.

## Independent results

- Separate synthetic processes checked explicit fresh creation and missing-load refusal, durable inspect after relaunch, exact UUIDv4 retry, conflict on another operation, and invalid zero, version-1 and invalid-variant UUID inputs. Existing journal bytes remained unchanged after rejected operations. A second fresh initialization was refused. Both platforms tested foreign workspace and device binding, plus a correctly initialized journal paired with the wrong repository identity.
- A genuine synthetic SwiftData repository held by another process caused recording to return busy and left the journal and source unchanged; recording succeeded after the owner exited. Another worker paused with an empty protected pending marker while holding both locks: inspection and competing recording returned busy. Two concurrent different operation IDs produced one winner; five independent races with the same ID per platform produced one recorded result, with the other busy or already recorded, and a fresh retry reconciled to already recorded.
- At all four initialization boundaries and five record boundaries, injected failures and actual worker self-SIGKILL were followed by inspection in a fresh process. Incomplete initialization was preserved and refused; a published ready marker could be inspected after process death. Pending-record crashes returned uncertain and blocked further recording without deleting the pending file. Post-rename crashes reloaded the committed ID and an identical retry returned already recorded. Injection after the pending-file attempt returned indeterminate. These tests establish observed process-death behavior, not power-loss or hardware durability.
- Empty/partial, future, malformed, unknown and non-v4 persisted markers were refused without mutation. Unknown files, symlink and hardlink replacements of a journal marker, missing repository, unexpected repository entry, and linked repository files were rejected; an outside sentinel stayed unchanged. The independent file snapshots used lstat and did not follow symlinks.
- The pending-file verifier observed zero length, mode 0600 and a fresh backup-exclusion value of true before journal content was written. Injected protection failure left an empty pending marker and the journal uncertain. On the simulator, clearing the existing active marker's exclusion produced a freshly observed false value; inspect and record both failed and preserved journal and repository bytes. This is a DEBUG synthetic protection verifier and an OS backup hint, not a physical encryption or backup guarantee.
- A positive external Release compile accepted the production journal API. Separate negative compilations rejected the synthetic initializer/boundary callback, failure enum, injected record method and a nonexistent clear method. A recorded journal was followed by a fresh process successfully opening the existing repository: this deliberate counterexample shows the journal does **not** enforce a fence. Any eventual consumer must serialize its own full commit against an authoritative fence; checking once before work is insufficient.

Logs, result summary, separate worker and adversarial drivers, source snapshots, backup-toggle probe and Release type-check probes are in [independent-fixtures](independent-fixtures/). The worker was incrementally extended after the main matrix solely to add the independent device-mismatch probe; no product source changed. Existing SwiftData save-failure regression tests emit synthetic paths in framework diagnostics, so framework-log redaction is not established.

All independent workers exited before task-owned host fixtures were removed. The dedicated simulator was shut down, deleted and confirmed absent. The journal cannot distinguish total sandbox erasure from a first install, and a restored older journal is not prevented by this standalone component. It does not prove stale-device protection, account authorization, durable deletion, safe stage cleanup, device-locked access or secure physical erasure.
