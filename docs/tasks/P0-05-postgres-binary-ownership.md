# P0-05 PostgreSQL generic scanner binary ownership

The lead owns this component. Baseline `ba53dc0`. Reconcile every generic
binary scanner row in the pinned ARM64 PostgreSQL image with its exact
path and owning Nix output. Retain all seven scanner rows and all eight
file paths, including both distinct Kerberos outputs at version 1.22.1.
Record the Bash patch-version and `libkrb5` name differences explicitly.
[Original image inventory](../handoffs/P0-05-supabase-image-license-inventory.md)

Bind the raw scanner location records to the original normalized rows,
registered Nix outputs, and independently checked initial and final NAR
trees. Recompute the binary file digests and their selected image layer
digest and DiffID. Use static parsing only. For a modified owning tree,
verify that the later operation touches neither the executable nor its
ancestors. Retain distinct byte digests and owner identities even when
the scanner combines versions. Do not infer license or source terms
from a scanner name, version or enclosing output alone.
[Initial and final NAR evidence](../handoffs/P0-05-postgres-nar-content.md)

Obtain separate independent code review and testing on the same
revision. Include replay and altered scanner, ownership, OCI, overlay,
ELF and path controls.
