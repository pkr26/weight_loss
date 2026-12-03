# P0-05 PostgreSQL server dependency evidence

## Identity

`P0-05-postgres-server-dependencies` is a LEAD-owned SEC-033 and O014 task
starting at `cb7dbd8`. It covers the exact PostgreSQL 17.6 executable in the
locked development image. Separate BACKEND code and evidence review and QA
testing are required. The task has no product requirement IDs.

## Outcome and owned paths

Recover the vendor cache archive through the recorded signed descriptor and
check its compressed and expanded sizes and digests. Read the regular
`bin/postgres` entry and match it to the prior locked image file. Inspect the
ELF's declared direct dependencies and search paths with the host's static
reader. Join each declared search root to the image owner index and locate its
retained notice evidence or record the specific gap. Own this brief, matching
handoff and evidence folder, and shared backlog and status bookkeeping.
[Binary owner](../handoffs/P0-05-postgres-binary-ownership.md)
· [Source and notice](../handoffs/P0-05-postgres-server-source-notice.md)
· [Image lock](../../config/toolchain.P0-supabase-images.json)

## Acceptance and limits

Bind the exact manifest, config, cache descriptor, source notice and ELF hash.
Require all declared dynamic dependency names, ordered search roots and exact
registered owner identifiers. Distinguish the ICU notice in the image, retained
owner-linked source notices, and unresolved owner-to-notice joins. Reject a
digest mismatch before inspecting the executable. Inspect it without executing
it. Static inspection supplies no runtime loader or transitive closure result.

This is development-only supply-chain evidence for the synthetic local
Postgres workflow. BACKEND owns a new dependency pin. SECURITY reviews notice
and source obligations when a pin or distribution changes. No runtime, data
schema, provider or deployment changes are needed.
