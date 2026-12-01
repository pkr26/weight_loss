# P2-01 protected recovery-stage admission

Implement the next bounded production-code foundation for protected recovery
staging without connecting it to the app or enabling real health data yet. Use
a separate versioned app-private namespace with explicit purpose/workspace
ownership markers, exclusive root/stage leases, Complete protection and backup
exclusion verified before copying any bytes. Stage only explicitly selected
regular files from an already verified, cooperating quiescent store under the
relevant lock; preserve SQLite/WAL/SHM coherence and fail closed if source
identity or stability cannot be established. Never log contents or paths.

Enforce explicit trusted count and streamed-byte admission limits, including
partial/active/unknown entries; fail closed without deleting or adopting any
unknown, unmarked, incomplete, active or potentially sole recovery copy. The
limits bound bytes copied by this component, not SQLite's future sidecar growth
or all disk usage. Keep stages and references protected and retained for process
lifetime; this component has no real-data cleanup/deletion API. Existing unmarked
V1/V2 staging remains untouched. Do not claim final recovery, retention, erasure
or production-health readiness: safe deletion requires a separately reviewed
redundancy/continuity/erasure-fence policy.

Test with synthetic data only: protection before byte write, workspace binding,
source-change and sidecar/coherence failure, count/byte boundaries, concurrent
processes, interrupted copy, unknown/link/hardlink cases and preserved files.
DEBUG-only simulator verification seams must be absent from Release. Independent
security review then separate testing required; physical device/backup and
all phase gates remain open.
