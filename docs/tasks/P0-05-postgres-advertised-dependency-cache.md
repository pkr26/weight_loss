# P0-05 PostgreSQL advertised direct dependency cache lookup

The lead owns this component. Baseline `e00b663`. Query both reviewed
public caches for the 126 exact direct recipes missing from the 5,964
verified recipe corpus. Retain all links from the 41 active candidate
owners to the missing recipes and keep the owner's empty registered
deriver separate from its advertised recipe.
[Reviewed source declaration trace](../handoffs/P0-05-postgres-advertised-source-coordinates.md)

Keep the full response inventory, including both positive controls and
any misses, conflicting paths or incomplete responses. This lookup
observes published metadata. Authenticate and extract available recipe
objects in a later component. Obtain independent code review and testing
on the same revision.
