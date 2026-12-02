# P0-07 implementation map regressions

The renderer now checks for a single real data element before updating the
interactive implementation map. Duplicate IDs, malformed slots and over-limit
output fail without rewriting the file. The Unicode round trip preserves the
surrounding template and keeps payload text inside the JSON script boundary.
[Independent code review](../../evidence/P0-07-map-regressions/independent-review.json)

Seven focused tests passed. The independent tester also exercised the Security
view in headless Chrome and reconciled 11 phases, 63 packages, 79 registered
screen/surface entries and 196 QA and security registry entries. The bounded
mutation runner reported 21 of 21 kills with no invalid, timeout or infrastructure
classifications. Changes to the live map status require fresh input fingerprints
for any later phase report. [Independent test](../../evidence/P0-07-map-regressions/independent-test.txt) · [Mutation report](../../evidence/P0-07-map-regressions/mutations.json)

The refreshed P0 projection and both current mutation inventories have
their own [verification record](P0-07-current-map-projection.md).
