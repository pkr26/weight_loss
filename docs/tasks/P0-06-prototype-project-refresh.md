# Task Brief: P0-06 prototype project refresh

- Work package/task: P0-06 / P0-06-prototype-project-refresh.
- Owner: LEAD `/root`; source provider: `/root/security_review`.
- Requirements: P0-NAV03–06 prototype preparation; no product requirement verified.
- Baseline: existing `Prototypes/Navigation/project.yml` and generated unsigned
  prototype; current source handoff supplies the `StudyPersistence` library.

Read the canonical README/status/decisions/plan, P0-06 backlog, workflow and
architecture/design/quality specs already governing this prototype. Own only
project YAML, generated Xcode project/Info.plist, this task/handoff and
`evidence/P0-06-prototype-project-refresh/`. Root retains shared ledger ownership;
the source author retains Swift/package/check files until freeze.

Add the `StudyPersistence` product dependency to the unsigned app target, then
regenerate with the selected, hash-verified XcodeGen2.46.0. Confirm both study
views and both package products appear in the project; recheck strict Swift6 and
iOS18 settings. Record generation/parser results and the actual failed native
build separately. Generation is not semantic native or runtime verification.

Only synthetic UI receipt metadata can be stored by this prototype. No health
store, production app, account, API, signing, deployment or migration is added.
Rollback is regeneration from the prior YAML plus source-compatible package;
never hand-edit generated project internals. Native/UI/accessibility/participant
acceptance and P0 exit remain pending full Xcode and required observations.

After source freeze, integrate before the independent source review/final host
checks. The pure-source mutation owner snapshots the Swift package separately;
this project metadata does not expand that run into UI coverage.
