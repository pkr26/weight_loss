# P2-01 guest workspace identity

Implement the first release-capable local identity component for guest storage:
a stable UUIDv4 WorkspaceID and per-install DeviceID, without an account or
fabricated AccountGeneration. Use the existing domain ID types and a dedicated
app-private, Complete-protected, backup-excluded versioned store. Serialize
concurrent processes; create atomically, preserve existing values on restart,
and fail closed rather than regenerating IDs when data is missing unexpectedly,
corrupt, unsupported, unavailable or a write fails. Never put health records,
consent, tokens, or medication data in this store or logs. Document first-install
versus loss/recovery semantics and leave account migration, reset/deletion and
real health database integration to later components.

Test synthetic creation/reopen across processes, UUID shape, stable identities,
concurrency, corruption, unknown version, injected failures and backup/file
protection checks. Simulator metadata may require a DEBUG-only isolated verifier;
no bypass may ship in Release. Actual iPhone lock/backup behavior remains
deferred. Independently security-review and separately test before advancing.
