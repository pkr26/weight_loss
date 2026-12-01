# P0-05 mutation runner boundary regressions

The lead owns this test component. Its baseline is `202336c`. A separate
code reviewer and tester each verify the same final revision.

The previous prerequisite campaign recorded four survivors in
`scripts/mutation_test.py`. Add regressions for malformed input-glob items,
absolute and parent-traversal globs, and matching executed unittest counts.
Verify that a complete passing mutant suite remains a survivor and that a
mutant that removes a discovered test counts as infrastructure even when
the remaining test passes. Check the actual command observations and use
synthetic workspace fixtures.

Run the full ordinary suite and the complete AST candidate inventory for the
runner. Retain every outcome, including cosmetic differences that the tests
may leave as survivors. This component changes neither gate scope nor score
rules, has no data migration, and does not establish phase acceptance.
