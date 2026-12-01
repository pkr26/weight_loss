# P0-05 Upstream notices for Edge registry archive gaps

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `0e1684f41905ebb718406defdbd9293e35a8d3cf`.
The offline replay reproduced the report byte for byte. The tester checked
all 56 archive digests, 87 Git trees and 97 captured source files. Fresh
pinned Git and raw file spot checks corroborated the capture. Four
repository tests and 16 independent controls passed.
[Independent review](../../evidence/P0-05-edge-registry-upstream-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-registry-upstream-notices/independent-test.json)

All 52 available source manifests match the registry version and license
expression. The report captures candidates for 41 packages and retains
11 with no candidates in their checked directories. The remaining four
packages name two SWC revisions that failed exact publisher API, raw file
and Git fetch checks. The candidate source trees for the three incomplete
publisher records match nine, eight and five overlapping archive files.
The report also retains inline attribution pointers and unmatched files.
[Full capture and replay](../../evidence/P0-05-edge-registry-upstream-notices/README.md)

The first revision could conflate a named notice with unavailable bytes
and a search with no candidate. The correction preserves unavailable
paths, verified and unproven scope, and checks that published source and
workspace manifest paths stay within the recorded package ancestry.
[Initial review](../../evidence/P0-05-edge-registry-upstream-notices/initial-review.json)
· [Initial independent test](../../evidence/P0-05-edge-registry-upstream-notices/initial-independent-test.json)

Complete attribution, notice delivery in the image and publisher signature
verification remain open. The next eligible component checks notices for
the remaining exact Cargo Git checkout witnesses. There is no app or
persistence migration.
