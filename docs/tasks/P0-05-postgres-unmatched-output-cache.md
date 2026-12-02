# P0-05 PostgreSQL unmatched output cache lookup

The lead owns this component. Baseline `bf1c6b1`. Query both public
caches for the 126 exact registered output paths without a matching
recipe declaration in the local corpus. Match each returned descriptor
to the locked registry path, NAR size and NAR hash. Preserve differing
descriptors, misses, failures and advertised derivations.
[Reviewed unresolved owner index](../handoffs/P0-05-postgres-unresolved-owner-index.md)
· [Image registry verification](../handoffs/P0-05-postgres-nix-closure.md)

Run a positive control on each origin. Keep the published descriptor
observations separate from cache signatures and build attribution.
Obtain independent review and testing on the same revision. Cover
path or metadata mismatches, duplicated inventories, HTTP failures and
reported deriver identities.
