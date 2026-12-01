# P1-04 local backend bootstrap

A guarded macOS task-only Supabase/Postgres bootstrap can start a synthetic
database, run a smoke query and stop while tracking its VM, engine and volume
identity. It does not select an existing Docker context or a hosted project.
The independent [security review](../../evidence/P1-04-local-backend-bootstrap/independent-review.md)
and [test](../../evidence/P1-04-local-backend-bootstrap/independent-test.md)
passed for bounded resource guards and two live restart/database cycles.

The independent tester did not repeat first-time VM creation or artifact
downloads; implementer evidence covers that initial run. PostgreSQL binds all
guest interfaces, and guest network isolation remains unverified. Use synthetic
data only. API, Auth, application migrations, gateway, RLS and deployment remain
separate open work. Old task-created profiles and synthetic volumes are retained
and stopped; no unrelated user resources were adopted or deleted.
