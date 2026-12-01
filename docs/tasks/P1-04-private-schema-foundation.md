# P1-04 private database schema foundation

Implement the first ordered local SQL migration for the documented private
health and control schemas, with default-deny privileges for public, anon and
authenticated roles. Do not expose application health tables, endpoints,
service-role credentials, production data or a claim of full RLS/gateway
authorization. Use the guarded synthetic local backend, and provide a
reproducible, narrowly scoped migration test runner that cannot target a remote
project or unrelated engine.

Run meaningful database negative tests under anon and authenticated roles,
including direct schema/table access and default grants on synthetic tables,
plus a migration repeat/rollback check where appropriate. Test with actual
Postgres, not SQL text inspection alone. Explicitly retain open acceptance for
real object-level RLS, verified JWT/session/consent, gateway bypass, and guest
network isolation. Have a separate security reviewer and tester inspect/run the
frozen component before advancing.
