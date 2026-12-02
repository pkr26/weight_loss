# P0-05 PostgreSQL recovered-recipe source coordinates

Independent code review and testing were green on
`24a388cb93407f6207481919ec9a7cbf2091c24c`. Both reproduced the
verification report byte for byte. The tester passed 31 controls and
independently checked the 6,677 registry rows, all 5,847 original
derivation NARs and the 25 cache recipes.
[Independent review](../../evidence/P0-05-postgres-cached-source-coordinates/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-cached-source-coordinates/independent-test.json)

The 38 owners declare 39 source associations across 26 paths. The
combined recipe inventory leaves all 38 owners unresolved, with 52
unique direct dependencies absent. The one observed util-linux 2.41.2
source matches a selected child output and its fixed flat hash. Three
other direct dependencies for that owner remain absent. The report
counts zero fully resolved sources.
[Report and replay](../../evidence/P0-05-postgres-cached-source-coordinates/README.md)
· [Cache lookup for all 52 dependencies](P0-05-postgres-missing-dependencies.md)

The first reader inflated the cached receipt without a limit and
exposed a traceback for truncated data. The final reader applies the
reviewed size bound and reports a controlled error. Earlier verdicts
remain archived.
[Initial review](../../evidence/P0-05-postgres-cached-source-coordinates/initial-review.json)
· [Initial test](../../evidence/P0-05-postgres-cached-source-coordinates/initial-test.json)
