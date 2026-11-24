# Task Brief

- Task/package: P0-05-container-readiness / P0-05.
- Owner: /root, IOS/BACKEND prerequisite engineering; independent reviewer:
  contract_baseline or security_review after the observed proof exists.
- Baseline: current blocked P0 status, observed Docker CLI 29.8.1, Colima 0.10.3
  commit `00f6c297e92a82c04a4ab507db0a61435650d7e8`, Lima 2.2.0.
- Owned paths: this brief, matching handoff, `evidence/P0-05-container-readiness/`
  and a fresh task-specific external developer cache. No production requirement ID.

Establish whether an isolated local Docker developer engine can run without Xcode.
Existing Colima instances are stopped and remain untouched. Use a fresh Colima and
Lima home, fresh Docker configuration, unique test profile, no mounts, no SSH-agent
forwarding/config edits, no automatic context activation and no templates. The
installed binary's immutable source lists a versioned Colima-core image with a
fixed SHA-512; retain exact image/source/version and compatibility evidence.

Acceptance: explicit safe target/profile, actual startup/engine metadata, empty
synthetic container namespace and unchanged default Docker context, followed by
stopping only the new task VM. A VM/engine failure stays a specific failed
criterion. No SQL migrations/backend feature tests, production connections, real
health data, provider credentials, purchases or global toolchain changes.

Follow D022/D033, architecture toolchain boundaries and security's isolated test
environment rule. This is P0 environment verification, not P1 backend implementation
or full bootstrap/native/phase proof. No store/API migration exists. Full Xcode,
native/accessibility/user/source and full-phase mutation gates remain independent.
