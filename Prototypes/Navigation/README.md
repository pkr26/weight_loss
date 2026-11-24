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

`Checks/` is a dependency-free invariant test harness, excluded from the app. The XCTest wrapper in `Tests/` can call the same suite when the framework is available. `NativeUITests/` contains planned native smoke checks, which have **not run**.

From the repository root, run the available pure-state checks with a scratch directory outside the source workspace:

```sh
swift run --package-path Prototypes/Navigation \
  --scratch-path /Users/pradeepreddy/Library/Caches/weight-loss-dev-tools/navigation-study/cli-checks \
  NavigationChecks
```

Current result: 46 named scenarios, 80,644 assertions, zero failures. The original
22 routing scenarios include all3,375 bounded length-three request combinations;
14 study-flow scenarios and10 receipt scenarios add failure/lifecycle checks and
actual temporary-file reload through a fresh store instance. This proves host
model/receipt behavior only. It does not prove native focus/VoiceOver, iOS process
relaunch/file protection or product persistence. Swift Testing macros and XCTest
are unavailable in the selected CLT environment. No concurrency suppression is used.

Generate the prototype-only project with the checksum-verified XcodeGen 2.46.0 cache binary:

```sh
/Users/pradeepreddy/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/unpacked/xcodegen/bin/xcodegen \
  generate --spec Prototypes/Navigation/project.yml --project Prototypes/Navigation
```

Generation and structural checks passed. `NavigationStudy.xcodeproj` includes the native host and UI-test scheme, uses Swift 6 strict concurrency and iOS 18, and points to the local pure-state package. It has no final product identifier/entitlement choice; `dev.local.NavigationStudy` is an unsigned prototype placeholder. Regenerate rather than hand-editing the project.

The SwiftUI/host/UI-test sources parse, but actual native compilation remains
blocked by missing full Xcode/SDK/framework/macro resources. Full native execution,
large-text/VoiceOver/appearance checks, participant findings and complete-phase
mutation acceptance remain required. Current Swift component mutation results
are recorded separately; historical one-file or Python scores do not cover all
current source or establish native acceptance.

The unregistered `prototype-nav://open/...` strings are study text input only. Supported route names are closed in `PrototypeLink`; queries, fragments, record IDs, mutation-like paths, user information and ports are rejected. Hidden Meds links open Settings without enabling mode. A sample identity switch clears routes, drafts, pending actions, local mode and pasted link text, and separately attempts the visibly pending receipt reset. “Save for study session” means memory only; process termination discards drafts and other sample choices. Only an explicitly saved UI-dismissal receipt can be restored.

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
retired/unreviewed study cards. The current 11 authored UI tests remain unexecuted.
The [strict host mutation report](../../evidence/P0-05-swift-mutation-repair/full-quality136.strict.json)
is 136/136 (100%) for the five compiled model/receipt sources and 46-scenario harness;
it excludes the currently unbuildable SwiftUI/native targets and cannot pass P0.
