# P1-06 foundation check entrypoint

Provide a reproducible local command that runs the existing, relevant offline
foundation checks for the iPhone domain packages, contract fixtures, backend
Deno parser and identity/session policy. Discover or accept explicitly configured
tool paths, enforce the repo-pinned versions and dependency locks, fail clearly
when prerequisites are missing, and return nonzero on failures. Avoid production
credentials, network access, app signing, remote services, and changes to user
data. Document exactly what the entrypoint does and does not verify.

Independently review and test success, prerequisite failure and propagated
test failure without tampering with real user configuration. This is one
component of P1-06: full CI, app UI/device tests, database integration, mutation
inventories and phase qualification remain separate.
