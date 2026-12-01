# P1-04 local backend bootstrap

Create reproducible local Supabase configuration and a minimal isolated local
bootstrap for the backend workspace, using pinned project tools and synthetic
fixtures only. Use the isolated container setup described in
docs/handoffs/P0-05-container-readiness.md, never an existing user project or
production credentials. Keep remote deployment and external accounts out of scope.

Establish database startup and a minimal fail-closed service foundation only
where it can be tested independently. Do not expose health tables or claim
authentication, RLS, migrations, sync or a functioning gateway before each has
its own implementation and negative evidence. Validate config, clean startup,
shutdown and no service credentials in tracked files; preserve explicit
blockers and errors if the environment cannot run. An independent security
reviewer and separate tester must verify the final component before advancing.
