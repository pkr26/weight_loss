# P0-05 draft-message branch-swap mutation

The reviewed food and Meds draft-resolution tests were run against the exact
campaign branch-swap mutant `mut_6aea7c93908bca3b`. Independent
[review](../../evidence/P0-05-draft-message-branch-swap/independent-review.md)
and [testing](../../evidence/P0-05-draft-message-branch-swap/independent-test.md)
passed. The baseline passed both tests; the mutant failed the intended visible
message assertions in both flows. The tester repeated the mutant run after
removing both simulator app and test runner and verified both installed hashes.

This is a targeted kill on a later test revision, not a recomputed campaign
score. The original report and the remaining P0 mutation findings remain open.
