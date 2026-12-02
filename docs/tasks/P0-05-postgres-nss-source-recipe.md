# P0-05 PostgreSQL NSS source recipe and fixed output signature

The lead owns this component. Baseline `8dff0f5`. Authenticate the exact
NSS source recipe selected by the certificate extraction recipe. Bind its
`out` term to the separately signed fixed recursive source descriptor.
Record compressed object, signed NAR, text address, all input references
and canonical fixed source path. Keep the descriptive alternate cache
deriver visible.
[Reviewed NSS trace](../handoffs/P0-05-postgres-nss-source-trace.md)

Download and replay the selected recipe object. The source tree bytes,
certificate notices and installed build provenance require separate
verification. Obtain independent code review and testing on the same
revision.
