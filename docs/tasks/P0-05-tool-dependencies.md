# Task Brief: P0-05 tool dependency evidence

## Identity

- Task: P0-05-tool-dependencies; work package P0-05.
- Owner: contract_baseline / IOS-BACKEND engineering; independent reviewer assigned by root.
- Baseline: root's `evidence/P0-execution/baseline.json` and current `config/toolchain.json`; no Git repository exists.
- Requirement IDs: prerequisite tooling only; no native capability verified.

## Outcome and scope

Investigate exact free developer dependency releases from official maintainer sources, retain release/license/checksum evidence, and run version probes from an isolated versioned user cache where practical. Produce candidates rather than claiming untested pins or changing the selected toolchain. Own only `config/dependency-candidates.json`, this brief, matching handoff and `evidence/P0-05-tool-dependencies/`. Root owns actual locks, tooling, shared status and decisions.

Read P0-05 acceptance, D021–D023/O014, architecture §2, SEC-033, agent workflow and root's P0-05 toolchain brief. Inputs are official release metadata/source/license files and local tool probes; output distinguishes metadata checks, artifact checksum verification, executable version probes and full-build compatibility. No production account, paid service, App Store sign-in, global developer-directory change, app/backend scaffolding or deployment is authorized by this task.

## Acceptance and verification

| Criterion | Evidence |
| --- | --- |
| Exact XcodeGen/SwiftLint/SwiftFormat/Deno/Supabase release provenance | Official version/tag, immutable commit where available, release timestamp, asset URL/hash and license source |
| Verified free artifact | Download only to versioned user cache; verify maintainer-published hash/digest before running; retain actual version result |
| CI evidence | Resolve official action tags to immutable commits and record runner-image mutability/compatibility limitations |
| Honest compatibility | Full Xcode/iOS/watch SDK/simulator and complete clean bootstrap remain blocked until actual execution exists |

No real health data, credentials or production data is used. No store/API migration occurs. A primary project's license does not audit all transitive binary dependencies. No downloaded binary is added to the repository or global PATH. The phase gate remains closed; root's mutation gate still applies to all executable implementation scope.
