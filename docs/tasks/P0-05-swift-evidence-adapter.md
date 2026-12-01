# P0-05 Swift host evidence adapter

- Work package P0-05 under D033. The LEAD implements the adapter. Separate agents perform code review and testing.
- Convert the independently reviewed 136-mutant host campaign to the `swift-assertion-v1` inventory and report. Preserve its exact source, test and tool scope. Keep the original evidence untouched.
- Reject stale source and harness inputs, unbound review evidence, altered baseline, missing or duplicate mutants, and mismatching log or receipt fingerprints.
- Verify that the resulting component passes the mixed gate's Swift reader using the current workspace. Keep native SwiftUI, native device behavior and whole-phase scope outside this result.
- Owned implementation path is `scripts/adapt_swift_host_evidence.py`. Tests and qualification output use separate paths. The adapter operates on existing synthetic archival evidence. There are no app migrations or deployment changes.
