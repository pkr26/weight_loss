# P0-05 PostgreSQL direct dependency cache lookup

The lead owns this component. Baseline `00c0b2b`. Query the two
published caches for the 52 exact direct dependency paths from the
reviewed recovered source-coordinate report. Reuse the checked cache
transport and record each result and one positive control per origin.
[Recovered source coordinates](../handoffs/P0-05-postgres-cached-source-coordinates.md)
· [Reviewed cache lookup](../handoffs/P0-05-postgres-missing-derivations.md)

Bind the requests to the immutable report, preserve misses and leave
recipe authenticity to verification of the actual objects. Obtain
separate independent review and testing on the same final revision.
Cover malformed or repeated paths and cache misses, transport failures,
and mismatched response identities.
