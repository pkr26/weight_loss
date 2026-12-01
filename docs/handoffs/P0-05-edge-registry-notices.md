# P0-05 Edge registry source archives and notices

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `4b12f95fc440ac8d1669b4a6dd90234094b65b42`.
The tester reproduced the archived report byte for byte, independently
checked all 430 compressed archive digests and reacquired four packages
including two versions with build metadata. Five repository tests and
20 independent controls passed.
[Independent review](../../evidence/P0-05-edge-registry-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-registry-notices/independent-test.json)

All 430 verified registry versions have packaged license expressions.
The report preserves 689 regular candidate rows backed by 281 distinct
notice byte sequences. It records all 56 packages without candidate
bytes. Of those, 53 have both a publisher repository and packaged Git
revision, one has a revision without a repository and two have a
repository without packaged VCS metadata.
[Archive and replay](../../evidence/P0-05-edge-registry-notices/README.md)
· [Full report](../../evidence/P0-05-edge-registry-notices/registry-notices.json.gz)

Filename-based collection leaves possible documentation and source-header
notices in those 56 packages open. Upstream source lookup is the next
eligible component. Complete linked membership, image notice delivery and
publisher signature verification remain open. There is no application or
persistence migration.
