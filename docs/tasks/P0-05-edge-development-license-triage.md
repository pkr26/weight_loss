# P0-05 Edge development image license triage

## Identity

`P0-05-edge-development-license-triage` is a P0-05 component owned by LEAD
at baseline `557cae2`. The applicable control is SEC-033 and the open decision
is O014. No product requirement IDs are part of this evidence task. Separate
BACKEND code and evidence review and QA testing are required.

## Outcome and scope

Record the declared dynamic ELF dependencies of the pinned Linux ARM64 Edge and
bundled ONNX binaries against the retained image inventory and notices. Record
the current development use, the source and owner behind each library, and what
would trigger a new license review. The scoped paths are this brief, the matching
handoff and evidence directory, and the shared backlog and status ledgers.

Read D022, the phase execution plan, SEC-033, the exact image and scanner locks,
and the independently reviewed ELF, Debian notice and ONNX receipts. The
historical Edge smoke check used an isolated synthetic request. The current
Postgres-only local configuration disables Edge. Treat image manifests, package
coordinates and notice digests as immutable inputs to this review.
[Image lock](../../config/toolchain.P0-supabase-images.json)
· [ELF evidence](../handoffs/P0-05-edge-elf-dependencies.md)
· [Debian notices](../handoffs/P0-05-edge-debian-notices.md)
· [Image compatibility](../handoffs/P0-05-supabase-image-compatibility.md)

## Acceptance and verification

| Control | Check | Expected result |
| --- | --- | --- |
| SEC-033 | Compare image and architecture across lock, ELF and notice receipts | Exact selection and package database hash agree |
| SEC-033 | Join each declared dependency and interpreter path to its installed file, Debian owner and SPDX notice receipt | Eight unique names, eight unique files and three exact owners, with no missing row |
| SEC-033 | Compare the bundled ONNX paths to the locked upstream library and notices | Three paths have matching binary digests and the upstream notice hashes match the lock |
| SEC-033 | Inspect development use, recorded owner and update triggers | Evidence remains tied to synthetic local use and a pin or distribution change reopens review |
| SEC-033 | Attempt the join with a mismatched archive, owner version or missing linked file | A mismatch prevents an affirmative disposition |

## Data and integration

The task reads public dependency metadata and retained synthetic test evidence.
It changes no binaries, deployment, app or data schema. Static linkage,
runtime-loaded dependencies, other shipped files, Postgres triage and full P0
approval remain open. Any future image or release distribution change requires
an updated dependency and notice review before it can rely on this evidence.
