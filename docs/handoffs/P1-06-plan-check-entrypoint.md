# P1-06 plan-check entrypoint

`make plan-check` runs the existing structural plan validator. The default
Make goal remains `foundation-check`. It now has a dedicated command for
checking the phase ledger, requirements, evidence paths and dependencies.
[Makefile](../../Makefile) · [Validator](../../scripts/validate_plan.py)

Separate code review and testing were green on
`59cad2f7fc167adafb811ba198f0948555bd8792`. Both checks passed on a valid
checkout. In a disposable copy, incrementing the reported verified count
without matching backlog evidence yielded the expected diagnostic and
Make exit 2. The actual phase flags and mutation approvals were unchanged.
[Local checks](../../evidence/P1-06-plan-check-entrypoint/implementation-checks.json)
· [Code review](../../evidence/P1-06-plan-check-entrypoint/independent-review.json)
· [Independent test](../../evidence/P1-06-plan-check-entrypoint/independent-test.json)

Phase acceptance still requires its own behavioral, integration, security
and mutation evidence. There is no data migration.
