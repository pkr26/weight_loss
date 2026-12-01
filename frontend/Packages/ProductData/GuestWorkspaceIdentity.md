# Guest workspace identity

The release-capable identity adapter stores only a randomly generated UUIDv4
workspace ID and per-install UUIDv4 device ID. It does not create an account,
account generation, credential, consent or health record. IDs are local
identifiers, never authorization. No app integration is provided by this task.

`createFresh()` is an explicit caller decision and succeeds only when the
identity directory does not already exist. `loadExisting()` never creates or
regenerates a missing or invalid identity. Existing partial state, unknown
files, malformed content and unsupported versions fail closed; failures do not
delete or overwrite evidence. A failure after atomic rename is indeterminate:
load the existing identity to resolve the result, never create another one.
The exclusive file lock serializes access by cooperating processes. A private,
Complete-protected directory and files are backup-excluded, with checks on each
operation. Backup exclusion is a platform hint, not proof of backup contents.

A missing directory alone does not prove first installation: deletion of all
identity evidence is indistinguishable from an empty sandbox. Before integration,
the application must explicitly authorize creation while coordinating with the
real workspace and protected database lifecycle; it must not interpret a load
error as permission to create. Account promotion, recovery, device replacement,
reset/deletion and health-store integration require separate designs and tests.
Simulators cannot establish physical lock/unlock or actual device backup behavior;
those checks remain deferred to a physical iPhone. Test paths, protection-check
injection and fault injection are compiled only in DEBUG and accept synthetic
paths under the process temporary directory.
