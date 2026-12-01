# P0-05 PostgreSQL Nix source coordinates

The lead owns this component. Baseline `c60300e`. Retain every one of
the 274 Nix scanner rows in the locked ARM64 PostgreSQL image. Verify
each owner's actual Nix registry record and look up its registered
derivation. Where a declared source path resolves to a unique named
output of a declared input derivation, record the source recipe, fixed
hash, flat or recursive mode and safe origin coordinates.
[Nix registry evidence](../handoffs/P0-05-postgres-nix-closure.md)
· [PostgreSQL source example](../handoffs/P0-05-postgres-server-source-notice.md)

Preserve all missing derivers, unsupported recipes, absent source
declarations and unresolved origins along with the matched records.
Read only the verified image metadata and archive. Treat derivations as
data. Keep the declared coordinates separate from fetched source bytes,
license terms and release notice delivery. The record supplies source
locations for the remaining license audit.

Obtain independent code review and testing on the same revision. Cover
the actual complete inventory, malformed or mismatched registry and
derivation data, ambiguous sources, unsafe origin strings, and missing
metadata cases.
