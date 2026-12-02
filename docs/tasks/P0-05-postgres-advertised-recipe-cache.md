# P0-05 PostgreSQL advertised recipe cache lookup

The lead owns this component. Baseline `913d2a6`. Query both reviewed
public caches for the 61 exact recipe names advertised by the retained
PostgreSQL output descriptors. Preserve every owner-to-recipe hint,
including corroborated hints and shared recipe paths. Retain all
observed misses or failures and a positive control on each cache.
[Output fingerprint evidence](../handoffs/P0-05-postgres-output-cache-signatures.md)

Limit this component to metadata discovery. The signed output metadata
tuple excludes the published deriver field. Confirming a recipe name
in a cache still leaves its bytes, output declarations and licensing
attribution open. Obtain independent review and testing on the same
revision, including the request inventory and response custody.
