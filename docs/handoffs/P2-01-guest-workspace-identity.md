# P2-01 guest workspace identity

The local identity component creates and loads stable UUIDv4 workspace and
installation device identifiers through separate explicit operations. It uses
a private, versioned, protected and backup-excluded file; corrupt or partial
state does not trigger silent identity regeneration. It requires no account.

Independent [security review](../../evidence/P2-01-guest-workspace-identity/independent-review.md)
and [testing](../../evidence/P2-01-guest-workspace-identity/independent-test.md)
passed for the bounded component, including process contention, crash and
relaunch. The simulator's real verifier fails closed when protection metadata
is unavailable. No physical-device protection/backup or app integration is
verified. Complete sandbox erasure cannot be distinguished from first install
without future coordinated lifecycle state; workspace reset must eventually
preserve installation DeviceID as specified.
