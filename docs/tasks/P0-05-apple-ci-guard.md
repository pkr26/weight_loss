# P0-05 Apple CI guard

LEAD owns `config/toolchain.P0-apple-ci.json`. SYSTEM reviews source alignment
and QA independently tests the same configuration. Reuse the existing doctor
without a new executable or workflow. Check the exact published image, Arm64,
explicit Xcode developer path, Xcode build and all four Apple SDK identifiers.

Prove an unpinned environment fails closed and that matching and drifted
observations produce the correct results. A hosted smoke build and actual jobs
remain separate. The configuration contains only public toolchain values and
requires no migration.
