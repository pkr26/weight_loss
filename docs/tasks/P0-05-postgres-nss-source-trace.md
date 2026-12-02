# P0-05 PostgreSQL NSS certificate source candidate trace

The lead owns this component. Baseline `4f2bcfa`. Reconcile the exact
active NSS certificate owner with its authenticated candidate recipe,
the input-addressed certificate extraction recipe, and its declared
source. Check the locked original image registry, then query both
reviewed caches for the exact source recipe and output paths. Preserve
the two positive controls, all misses and the original empty registered
deriver.
[Prior candidate graph](../handoffs/P0-05-postgres-advertised-resolved-sources.md)

Trace the declared input label and certificate file path from the retained
literal recipe. Treat cache results as published observations. Source
object authentication, certificate bytes and installed build attribution
require separate evidence. Obtain independent review and testing on the
same revision.
