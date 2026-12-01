# P0-05 Python unittest mutation evidence

Baseline `5c5eccb`. The lead owns the Python mutation runner, its gate handoff
and the regression tests for both. Independent review and testing assess the
same frozen revision.

The archived P0 prerequisite campaign counted four unittest discovery
aborts as kills. All seven current P0 Python mutation groups use unittest
discovery. Require evidence of a completed run with at least one executed
test before accepting the exit as a baseline pass, survivor or kill. Use a
structured unittest result to reject loader, class/module and per-test fixture
failures even when their diagnostics precede the retained output tail. Match
completed method and skip counts to the clean baseline. A skipped subtest
does not count as a skipped test method. Preserve test-method assertion failures and errors as
behavioral outcomes. The existing generic command interface keeps its
current behavior.

Validate the same receipt in the phase gate. Run the runner and gate suites
using real subprocess fixtures for discovery, empty/skipped tests and
behavioral failures. Retain the archived report. This change invalidates
prior unittest reports for a future gate until campaigns are refreshed. The active
Python plans fingerprint the observer and put its own behavior in scope. The
campaign uses the selected source root’s observer.
