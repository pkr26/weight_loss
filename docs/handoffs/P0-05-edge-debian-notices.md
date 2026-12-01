# P0-05 Edge image Debian notices

Independent code review by `/root/execution_review` and independent testing
by `/root/native_audit` were green on
`6de7ae378d493cf5b732c6274661c3b6fe296420`. They verified six image layers
and matched all 15 Debian `NOASSERTION` rows to the installed package and
its copyright file. Three GCC package aliases point to the dependency
`gcc-12-base` with the same source version.
[Review](../../evidence/P0-05-edge-debian-notices/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-debian-notices/independent-test.json)

All ten referenced common-license paths and all ten legacy excerpts matched
their hashes. The final excerpts include the source wording for base-files,
glibc utilities and libselinux's Debian changes. The original scanner
declarations are retained. This evidence covers the recorded Debian notices.
Complete installed-file attribution, the dependencies linked into Edge,
OCI publisher signatures and the P0-05 license gate remain open.
[Image receipts](../../evidence/P0-05-edge-debian-notices/README.md)
