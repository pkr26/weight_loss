# P1-06 plan-check entrypoint

`P1-06-plan-check-entrypoint` starts at `1a8b022` under D046. The lead
implements the standard `make plan-check` command. Independent code review
and testing use one exact revision. This component checks plan structure and
has no product requirement acceptance or data migration.

Reuse `scripts/validate_plan.py` through the Makefile's isolated Python
invocation. Keep the default Make goal and the existing generation and
offline checks. The valid playbook must pass from a clean checkout. A
disposable fixture with an inconsistent verified-requirement count must
produce the validator diagnostic and a nonzero Make exit. Phase gates stay
separate from the command.

Owned paths are `Makefile`, the README command reference, this task and its
handoff and evidence, and the shared status and backlog map.
[Standard commands](../agent-workflow.md#standard-command-interface)
