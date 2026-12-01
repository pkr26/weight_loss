# P2-01 recovery-stage cleanup investigation

Existing recovery-candidate stages may contain the only recoverable copy and
must not be reclassified as disposable. No automatic cleanup has been enabled.
The proposed inspection-only stage would need its own explicit version, an
authoritative erasure/reset fence, coordinated repository writes and durable
proof that the validated stage and its source are still safe to compare.

Independent synthetic feasibility testing compared three source and admitted
stages after both owning processes exited. Their database and WAL files matched
byte for byte, but each 32 KiB shared-memory file differed (9, 7 and 7 byte
positions). An exact comparison of the entire file set would therefore refuse
all three examples. Ignoring or normalizing shared-memory files requires a
separately reviewed SQLite coherence argument; this experiment does not prove
that doing so is safe. The [synthetic comparison](../../evidence/P2-01-recovery-cleanup-investigation/synthetic-comparison.log)
and [independent test plan](../../evidence/P2-01-recovery-cleanup-investigation/test-plan.md)
are retained with the project.

SwiftData may retain database handles until process exit. A simulator child
process is useful for testing but is not a supported shipping iOS lifecycle
assumption. A possible two-launch protocol remains a design hypothesis and
must be evaluated against fence coordination, changed sidecars and device
behavior. Multi-file deletion is not atomic: an interrupted operation must
preserve remaining artifacts until separately authorized recovery is proven.

The investigation does not establish production cleanup, erasure, backup or
power-loss guarantees. The next independently testable work is an erasure
fence, followed by integration that actually enforces it across reads, writes,
recovery, replay and uploads before any deletion claim can be made.
