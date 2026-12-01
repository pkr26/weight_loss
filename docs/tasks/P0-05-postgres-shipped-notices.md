# P0-05 PostgreSQL image notice files

The lead owns this component. Baseline `afbae9b`. Retain the 13 notice
files already identified in seven active Nix outputs in the pinned
PostgreSQL image. Verify exact file hashes, scanner package identities and
the initial and final NAR hash and size for each owning output. Preserve
the unchanged scanner declarations. A bundled subcomponent's notice
remains scoped to the file path where the image ships it.
[Notice candidates](../../evidence/P0-05-postgres-nix-closure/notice-candidates.json)
· [Final image content verification](../handoffs/P0-05-postgres-nar-content.md)

Read from the private, digest-checked image archive. Use only the regular
files named by the independently reviewed evidence. Write original bytes
in a deterministic archive with relative paths and a manifest that
reports the image, scope, file digests and package binding. Keep evidence
separate from distribution. The broader license and notice audit remains
open for all other paths and for the full dependency and license terms of
these seven components.

Obtain independent code review and independent testing on the same
revision. Verify the exact image replay and altered/missing file, path,
layer, store hash, duplicate and scanner identity controls.
