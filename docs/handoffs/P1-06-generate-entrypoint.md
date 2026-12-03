# P1-06 pinned native generation entrypoint

`make generate` rebuilds the product Xcode project from `frontend/project.yml`.
The wrapper copies the pinned archive into a temporary directory, verifies its
digest, then verifies the extracted executable before running XcodeGen with
the bundled presets. The confirmed archive is available at the documented
local cache path on the current Mac.
[Entrypoint](../../Makefile) · [Generator](../../scripts/generate_native_project.py)
· [Cache location](../../frontend/README.md)

Separate code review and testing were green on
`47ebbd4211f5d810d5207ba81d51162eb341338d`. The independent tester used a fresh
archive of the checkout and reproduced 101 frontend files byte for byte from
both the standard cache and an alternate path with spaces. Missing and corrupt
archives and a changed executable digest failed with exit 2 before changing
any output bytes or modification times.
[Local checks](../../evidence/P1-06-generate-entrypoint/implementation-checks.json)
· [Code review](../../evidence/P1-06-generate-entrypoint/independent-review.json)
· [Independent test](../../evidence/P1-06-generate-entrypoint/independent-test.json)

This is local generation evidence. Remaining P1 entrypoints, CI and the
complete phase gate have their own requirements. There is no data migration.
