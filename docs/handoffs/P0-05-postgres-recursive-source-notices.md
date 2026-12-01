# P0-05 PostgreSQL recursive source notices

Independent code review and testing were green on
`b24f995329245f67d4bb5a0e3a8b0905079d0db9`. Both reproduced the final
report and notice archive byte for byte. The reviewer passed 27 negative
controls. The tester passed 85 controls, independently verified all 28
locked tree hashes and checked all 29 retained notice files.
[Independent review](../../evidence/P0-05-postgres-recursive-source-notices/independent-review.json)
· [Independent testing](../../evidence/P0-05-postgres-recursive-source-notices/independent-test.json)

The original Plan Filter and Safeupdate requests returned 404. The
publisher's renamed Plan Filter archive and a content-addressed Nix
cache object recovered the two exact trees. The report preserves the
original attempts, both recovery digests and the distinct Safeupdate
cache deriver. The pgTAP 1.3.1 and 1.3.3 notice files preserve lines
94–113 of their independently verified source READMEs. The 23 flat
sources are recorded separately. Broader package attribution and
complete distribution notices remain open.
[Recursive report and replay](../../evidence/P0-05-postgres-recursive-source-notices/README.md)
· [Flat source notices](P0-05-postgres-flat-source-notices.md)

The first revision accepted contradictory recipe hash fields, weakly
typed recovery codes, failed-response body claims and inconsistent cache
descriptors. Deep TAR input could abort the collector. The final revision
checks those fields before attributing evidence and bounds both tree
readers. The earlier results remain archived.
[Initial review](../../evidence/P0-05-postgres-recursive-source-notices/initial-review.json)
· [Initial testing](../../evidence/P0-05-postgres-recursive-source-notices/initial-test.json)
