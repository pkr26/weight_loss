# P0-05 planning validator mutation campaign repair

The lead owns this component. The baseline is `1b50d03`. A separate reviewer
and tester must approve the same final revision.

The independent check of the `713fad0` campaign retained 158 behavioral kills,
four survivors, seven timeouts and one fixture failure in the 170-point
inventory. The report is incomplete. The CLI guard mutant ran the command on
import and interrupted primitive-fixture setup.
[Archived first campaign](../../evidence/P0-05-python-current-initial-attempt/attempt.json)

Reuse the structured CLI import and help checks already used by the other
Python tools. Keep primitive fixture setup available so the entry-point
regression is directly observable as test behavior. Exercise existing
validation of unknown phases with known dependencies and incomplete or
duplicate active claim references. Keep all baseline fixture operations and
per-case filesystem independence. Use macOS copy-on-write fixture copies
and retain ordinary copying on other hosts to reduce clone contention.

For component review, run the ordinary suite and independently reproduce the
four exact formerly unresolved candidates covered by these regressions. Bind
the tests to the frozen source and observer. A separate fresh 170-candidate run
is required for the phase gate. Keep every unresolved row from the earlier run
and the new full campaign. The validator implementation, candidate scope and
phase gate remain the same. Only the testing dependency list now includes
the reused CLI helper.
