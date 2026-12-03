# Native Apple apps

This is the production frontend workspace for iPhone, Apple Watch, widgets,
complications and App Intents. SwiftUI owns presentation and Swift packages
separate feature views, platform adapters, persistence adapters and pure domain
rules.

- `project.yml` defines the first iPhone target. P1-01 owns the remaining target configuration.
- `Apps/` holds the iPhone entry point and composition root.
- `Packages/` will hold Swift modules and their unit and integration tests.
- Product UI uses local repositories for guest workflows. Cloud requests go
  through the backend gateway when applicable consent permits them.

From the repository root, run `make generate` to regenerate the app project.
The command uses the XcodeGen archive pinned in
[`prototype-tools.lock.json`](../config/prototype-tools.lock.json). It defaults
to `~/Library/Caches/weight-loss-dev-tools/xcodegen/2.46.0/xcodegen.zip`.
Set `FASTING_XCODEGEN_ARCHIVE` to use another local copy of the same archive.

The [existing navigation study](../Prototypes/Navigation/README.md) remains a
separate synthetic target. Its results are useful for native interaction design.
See the [architecture](../docs/architecture.md#3-proposed-repository-layout),
[shared contracts](../Contracts/README.md) and [phase plan](../docs/implementation-plan.md).
