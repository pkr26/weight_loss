# Task Brief: P0-05 Xcode acquisition route

- Task/work package: P0-05-xcode-acquisition / P0-05.
- Owner: `/root/xcode_acquisition`; review/integration owner: LEAD `/root`.
- Requirement/control scope: O014 native toolchain prerequisite; no product
  requirement, native build, security-control implementation or phase acceptance.
- Baseline: current README/status/decisions/plan/P0-05/workflow and linked
  architecture/security/quality/platform constraints. Historical Xcode27.1 is not
  current availability evidence; selected CLT cannot build the native study.

Determine whether an exact, official, free Xcode acquisition route is actually
available here without credentials, purchases, privileged operations, terms
acceptance on the user's behalf, browser/account-state extraction or disruption
to existing applications/VMs. Consult current official Apple and upstream MAS/
Homebrew evidence; retain source/version hashes and harmless local observations.
Account availability remains unknown unless a supported non-sensitive read-only
probe genuinely establishes it.

Own only this brief, `docs/handoffs/P0-05-xcode-acquisition.md`,
`evidence/P0-05-xcode-acquisition/` and a fresh isolated small-tool cache if needed.
Root owns shared status/backlog/specifications and any acquisition/install choice.
Do not run MAS get/install, sudo, Apple sign-in, agreement acceptance, global
developer selection or a large Xcode download in this subtask. A concrete official
route can be prepared for root review; documented prerequisites are not proof that
they are currently satisfied.

Acceptance: distinguish free public metadata from authenticated downloads; identify
exact current tool metadata and whether it permits version selection; recheck the
existing native-environment failure through minimal probes; record any available
safe route or the exact unmet prerequisite. Source/command evidence must not
contain account identifiers, credentials, cookies or signed URLs. No production
data, dependency migration or product source changes are involved.

Next: root reviews the actual route and continues native setup only when its
authorization, exact version, integrity/licensing and environment prerequisites
are concrete. Existing CLI tests/mutation work proceeds independently; no P0 gate
or later phase is passed by this investigation.
