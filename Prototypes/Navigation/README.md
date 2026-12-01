# Native navigation study source

This is a **synthetic P0 interaction prototype**, separate from the production app. It has SwiftUI source and runnable Foundation navigation/study models. Its only durable state is a minimal UI-dismissal receipt: version1, opaque study UUID generation and a Boolean dismissal flag. It contains no timer, health/food/medication record, durable draft/history/plan, account, network, clinical policy, purchase or production link registration.

Current source-backed tab order and optional Meds placement remain unknown. Launch requires an explicit provisional layout choice; both offered orders are original study configurations, visibly labeled unverified. They cannot freeze the production order or close P0-06 source-evidence acceptance.

`Sources/NavigationState/` contains typed routes, per-root stacks, in-memory study drafts, focus/return targets, Settings-only local Meds controls, save/discard/cancel interruption and closed study links. `Sources/NavigationUI/` and `PrototypeApp/` host that model in SwiftUI. Global Add and Today open the same synthetic food editor; Explore owns discovery and Me owns attempts/history. Sample End remains reachable from Today, route detail, editor and the pending-decision alert; it performs no fast mutation.

Fixed disrupted-day previews require explicit acceptance and a future sample day;
edit/cancel/stale/expiry paths retain prior choices. Voluntary return/non-fasting
choices never grant eligibility. Separate examples explain draft/local/queued/
acknowledged/conflict/stale/missing/known-zero/unavailable/export states without
performing those operations. These are presentation fixtures, not product models.

`Sources/StudyPersistence/` isolates a single actor per private receipt file,
atomic replacement, revision/generation fences and late-result presentation
tokens. Missing, corrupt, unsupported and unavailable are distinct from confirmed
dismissal/reset. The file is excluded from backup; iOS protection is declared but
has not run on iOS. No cross-process storage or production outbox is offered.

`Checks/` is a dependency-free invariant test harness, excluded from the app. The XCTest wrapper in `Tests/` calls the same suite. `NativeUITests/` runs the synthetic flows with XCUITest. See the [native execution handoff](../../docs/handoffs/P0-06-native-execution.md) for the baseline and current simulator results.

Run the pure-state checks from the repository root. The command uses a user-local scratch directory.

```sh
swift run --package-path Prototypes/Navigation \
  --scratch-path "$HOME/Library/Caches/weight-loss-dev-tools/navigation-study/cli-checks" \
  NavigationChecks
```

The recorded run passed 46 named scenarios with 80,644 assertions. The original
22 routing scenarios include all 3,375 bounded length-three request combinations.
14 study-flow scenarios and 10 receipt scenarios add failure/lifecycle checks and
actual temporary-file reload through a fresh store instance. This proves host
model/receipt behavior only. Actual native behavior has its own test evidence.
The package XCTest wrapper passed under full Xcode 27.2.

Generate the prototype-only project with the checksum-verified XcodeGen 2.46.0 cache binary:

```sh
"$HOME/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/unpacked/xcodegen/bin/xcodegen" \
  generate --spec Prototypes/Navigation/project.yml --project Prototypes/Navigation
```

Generation and structural checks passed. `NavigationStudy.xcodeproj` includes the native host and UI-test scheme, uses Swift 6 strict concurrency and iOS 18, and points to the local pure-state package. It has no final product identifier/entitlement choice; `dev.local.NavigationStudy` is an unsigned prototype placeholder. Regenerate rather than hand-editing the project.

The app and UI-test targets build on iOS Simulator under Xcode 27.2. The study
still needs large-text/VoiceOver/appearance checks, participant findings and
complete-phase mutation acceptance. The archived Swift component mutation result
covers its frozen host scope.

The `prototype-nav://open/...` scheme is registered by the synthetic study target. An OS-delivered link waits in memory for the initial layout choice. Once a layout is active, links follow the same draft review and closed `PrototypeLink` route list as the study text input. Queries, fragments, record IDs, mutation-like paths, user information and ports are rejected. Hidden Meds links open Settings with mode still off. A sample identity switch clears routes, drafts, pending actions, local mode and pasted link text, and separately attempts the visibly pending receipt reset. “Save for study session” means memory only. Process termination discards drafts and other sample choices. Only an explicitly saved UI-dismissal receipt can be restored.

The Dark rendering test passes a launch-scoped appearance key to the synthetic
Debug app. It verifies the actual SwiftUI traits and captures the full End
label at the largest text size. System appearance delivery remains a separate
check. [Dark rendering handoff](../../docs/handoffs/P0-06-dark-end.md)

See the [task handoff](../../docs/handoffs/P0-06-native-navigation-prototype.md) and [actual evidence](../../evidence/P0-06-native-navigation-prototype/) for precise limits. No full protocol scenario or product requirement is marked verified by these source checks.

Later checkpoints: [study flows](../../docs/handoffs/P0-06-study-flows.md),
[dismissal restoration](../../docs/handoffs/P0-06-study-choice-restoration.md) and
[project refresh](../../docs/handoffs/P0-06-prototype-project-refresh.md).

The [host-check quality handoff](../../docs/handoffs/P0-06-host-check-quality.md)
records explicit model-versus-foreign-IO diagnostics and the latest46-scenario
freeze. [Earlier eight authored native checks](../../docs/handoffs/P0-06-native-flow-checks.md)
remain unexecuted; their parser/static review does not establish native behavior.

The [protocol-fixture handoff](../../docs/handoffs/P0-06-protocol-fixtures.md)
adds the shared synthetic attempt identity, explicit cancel/confirm/End review and
retired/unreviewed study cards. The handoff records the earlier source-only checkpoint.
The [strict host mutation report](../../evidence/P0-05-swift-mutation-repair/full-quality136.strict.json)
is 136/136 (100%) for the five compiled model/receipt sources and 46-scenario harness;
it excludes SwiftUI and iOS-only targets and cannot pass P0.
