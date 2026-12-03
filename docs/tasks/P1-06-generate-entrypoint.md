# P1-06 pinned native generation entrypoint

This QA component starts at `28e7add` under D046. It implements the documented
`make generate` entrypoint for the product Xcode project. It has separate
independent code review and testing on the same revision. No product
requirement acceptance is claimed by project generation.

Use the existing XcodeGen release lock for the archive and executable digests.
Extract the verified archive in a temporary directory so the executable and
its preset files come from the same release. Reproduce the project from
`frontend/project.yml` on the normal Makefile entrypoint. A missing or changed
archive must fail before touching generated output. Accept an explicit local
archive path for fresh checkouts and use the documented tool cache by default.

Owned paths are `Makefile`, `scripts/generate_native_project.py`, the frontend
README, this brief, the corresponding handoff and evidence, and the status and
backlog ledgers. A clean checkout, a corrupt archive and generator parity are
the component checks. CI deployment, other entrypoints and phase acceptance
remain separate. Generation changes no data schema.
[Entry point contract](../agent-workflow.md#standard-command-interface)
