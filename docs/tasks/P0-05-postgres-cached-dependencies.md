# P0-05 PostgreSQL cached direct dependency verification

The lead owns this component. Baseline `ac3aaf7`. Verify the Ed25519
signatures and retrieve the 52 exact NixOS objects located by the reviewed
dependency survey. Check the compressed representation, signed NAR and
text content hash, store path, canonical regular file and exact input
references. Inspect the recipe term as data for Linux ARM64 builders or
the built-in source fetcher.
[Direct dependency survey](../handoffs/P0-05-postgres-missing-dependencies.md)
· [Reviewed recipe verification](../handoffs/P0-05-postgres-cached-recipes.md)

Retain the download observations and all per-recipe outcomes. Obtain
separate independent code review and testing on the same revision.
Exercise altered scope, missing downloads, bad signatures, malformed
archive data, transport contradictions and changed recipe input sets.
