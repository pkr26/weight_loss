# Independent security review: experimental reset-intent journal

**Verdict: GREEN for the isolated, non-enforcing journal primitive.** Separate independent testing on this frozen revision is required. It is not an authoritative erasure/reset fence and does not itself block any data flow, clear data, authorize cleanup, or establish a completed reset.

## Reviewed revision and SHA-256

- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/ExperimentalResetIntentJournal.swift`: `6a26369fba5a4a4b6617f80b25a184cd8583994cb6da61a459cd3fd84cc107f3`
- `frontend/Packages/ProductData/Tests/ProtectedLocalStoreTests/ExperimentalResetIntentJournalTests.swift`: `d1fd8064a94bcb4f55df7d2d43b274611da06dfdd1241f67a49e1acc3bdc8e0c`
- `frontend/Packages/ProductData/ExperimentalResetIntentJournal.md`: `514ed3fe49ab0cb5dd2ea1746ca555791fe6d8d793bcec2a3f1b4bb0022fe0ef`
- `frontend/Packages/ProductData/Sources/ProtectedLocalStore/GuestLocalRepository.swift` (unchanged): `4541794b1ec4af2c6fa4c0c64259e35385e0d12bc3dc4ef613afde6b5c355f66`
- `frontend/Packages/ProductData/Package.swift` (unchanged): `af05d50ccc8b2737076b9721357b8d4e476b22b3c8839d6ed3b5b852163d4446`

## Findings

- Explicit fresh creation does not adopt an existing or partial root. Inspection and recording fail closed on missing, unknown, malformed, linked, unprotected or mismatched files. The versioned journal binds workspace and device and validates RFC-variant UUIDv4 operation IDs both on input and persisted reads. Identical intent retries return `alreadyRecorded`; a different operation conflicts. IDs are sensitive metadata; public errors do not include paths, identifiers or health content.
- Recording obtains the journal lock and then the actual V2 repository lock before validating its identity and writing. A live repository actor holds that latter lock until process exit, so an external recorder is busy; an owner-mediated handoff or different integrated protocol is not implemented. Locks coordinate participating processes only. The journal does not block existing V2 reads/writes or admission once recording ends.
- The pending file is exclusively created, checked for Complete protection and backup exclusion before writing, flushed and renamed without replacement; the directory is synchronized. Failures after file creation return indeterminate, and any leftover pending file blocks inspection/recording rather than being deleted. An apparently visible marker after an indeterminate return is not proof of power-loss durability. The implementation has no clear/completion method and does not claim erasure.
- A missing or entirely restored/rolled-back journal cannot prove no earlier reset or erasure occurred. `notRecorded` describes this one journal only. Future authoritative enforcement must coordinate every relevant repository, staging, restore, sync and extension operation under a reviewed lifecycle/locking protocol; it must not rely on a read-and-release check, a missing file, or this experiment alone. It must preserve workspace/device and server-issued generation semantics without inventing an account generation.
- The implementer reports 67/67 full ProductData host tests, 7/7 targeted iOS simulator tests, and a successful Release build with DEBUG test seams absent. The reviewer inspected source, documentation, hashes and log summaries; separate process-crash, lock and Release-seam tests are still required.

Real iPhone locked-device/backup and power-loss behavior, durable lifecycle/restore authority, end-to-end suppression, erasure, cleanup and app integration remain open. The journal is not connected to the product.
