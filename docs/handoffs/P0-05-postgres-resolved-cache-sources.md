# P0-05 PostgreSQL sources with authenticated direct dependencies

Independent code review and testing were green on
`437c637d9d788793a8820480d775c67938bfbc98`. Both reproduced the report
byte for byte. The reviewer passed six negative controls. The tester
passed 26 controls and independently checked all 5,847 image recipe
NARs, 77 cached files and the 38 registered owner output bindings.
[Independent review](../../evidence/P0-05-postgres-resolved-cache-sources/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-resolved-cache-sources/independent-test.json)

The combined recipe inventory contains 5,924 files. All 38 recovered
owners have complete direct dependency evidence. Their 39 associations
identify 26 exact fixed outputs, with usable origins for 24 outputs
across 34 owners. The three libxml2 owners and one GMP owner retain
exact fixed hashes with unresolved origins. The two earlier exact
source overlaps are glibc and GMP. All selected source outputs are
absent from the image copy layer. Receipt verification proves the
coordinates and leaves source retrieval and notice verification open.
[Report and replay](../../evidence/P0-05-postgres-resolved-cache-sources/README.md)
· [Authenticated dependencies](P0-05-postgres-cached-dependencies.md)
· [Nineteen recovered flat source notices](P0-05-postgres-recovered-flat-notices.md)
· [Four recovered recursive source notices](P0-05-postgres-recovered-recursive-notices.md)
· [Libxml2 origin exception](P0-05-postgres-libxml2-source-exception.md)
· [GMP mixed-origin exception](P0-05-postgres-gmp-source-exception.md)
