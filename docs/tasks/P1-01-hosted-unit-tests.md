# P1-01 hosted iPhone unit-test target

## Identity

P1-01-hosted-unit-tests is an IOS component owned by `/root` from `1fb7de6`.
Separate independent code review and simulator testing are required on the
same revision. This component adds build and test coverage for the existing
local Meds preference boundary. The work package has no direct product
requirement IDs. `medication.mode` acceptance remains with its owning work.

## Outcome and scope

Generate `FastingAppTests` from `frontend/project.yml` and add it to the
existing scheme test action. Use an injected actor-backed synthetic store to
exercise successful preference loading and saving and a failed save. The
test must run in the app host on an owned simulator. The existing UI test
target stays in the scheme and the project keeps its iPhone, Watch and
embedded widget targets.

Owned implementation paths are `frontend/project.yml`, the generated
`frontend/FastingApp.xcodeproj` and `frontend/Apps/iOS/FastingAppTests/`.
Owned planning and evidence paths are this brief, the same-named handoff and
evidence directory, the D046 execution documents, `docs/status.json`,
`docs/backlog.json` and the generated status map under `output/`.

## Acceptance and verification

Use XcodeGen 2.46.0 verified against the developer tools lock and Xcode 27.2
build 27B52. Regenerate from YAML, run only `FastingAppTests` on an owned
iPhone simulator, and check the generated scheme and build graph. Verify that
a committed save reaches the model and store and a failed save keeps the
prior value. Record actual XCTest results and clean up the owned simulator.

D046 allows this local component with P0 dependencies open. Keep the parent
P1-01 package blocked while those dependencies are unverified. Both phases
retain their acceptance gates. This component changes no production settings,
user data, entitlements or persistence schema.
[Execution plan](../phase-execution.md) · [Architecture](../architecture.md)
