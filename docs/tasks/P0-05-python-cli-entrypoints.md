# P0-05 Python CLI and import boundaries

Baseline `ecbb6b9`. The lead owns the affected Python prerequisite tests,
their shared CLI fixture and the matching mutation inventory inputs. A
separate reviewer and a separate tester assess the same revision.

Verify that the contract validator, doctor, mutation runner and phase gate
import without reading CLI arguments, and that an explicit help invocation
shows usage. Keep behavioral unit tests available if a script incorrectly
enters its command during discovery. Probe ordinary import in a separate
process, where an unexpected exit causes an actual failing assertion.

Reproduce each of the four original guard inversions through the current
mutation driver. Require a passing matching baseline and completed behavioral
test receipt for every target. Keep the old discovery failures archived.
