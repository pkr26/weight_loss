# P1-06 ProductData offline test integration

Extend the reviewed offline foundation check to run the current ProductData
Swift package tests in its own task-owned scratch location. Keep its OS network
denial, dependency integrity and honest Swift filesystem-write limitation; do
not remove live SwiftData files before the test process exits, use real health
data, or touch an existing user's test directories. The command must propagate
missing tools and test failures and remain backward-compatible for the other
check groups.

Run independent source review and separate tests for success, ProductData test
failure propagation, scratch cleanup and unchanged old checks. No iOS physical
device, full CI, phase, real-data or security-gate claim follows.
