# Independent review: ProductData offline check integration

**Verdict: GREEN for the reviewed offline runner change.** Independent testing remains required. This review does not establish a phase gate, production security, real health-data behavior, iOS device behavior, or complete CI.

## Frozen files and SHA-256

- `scripts/check_foundation.py`: `b5da3deda3a66439e38ca4ded188c98c7004c91a99ddb6a055e9760ce0ba57c9`
- `scripts/tests/test_check_foundation.py`: `b0d4616abd5281dc96c00a11bda4ab09401832900a3ed5546b24aef93de4bed5`
- `scripts/README-foundation.md`: `660b127aa18b27b4470537ef990501cd4f242ad22f10db2e045a0ffb6eb0baea`
- `Makefile` (unchanged): `11e50b6b176411fb9551eb44005b70633508c50e6fd5ab64e440159575e1d554`

## Review findings

- The ProductData suite joins the existing checks, with the same pinned Xcode, Swift, Deno and JOSE validations and the same operating-system network-denial profile. The ProductCore and ProductDesign dependency lists must remain empty; ProductData's manifest must match the single expected local ProductCore dependency exactly, and ProductCore is independently checked. Automatic Swift package resolution and prefetch remain disabled. Manifest evaluation and source code are trusted, not an adversarial code sandbox.
- Test fixture roots are assigned explicitly in the sanitized child environment. The runner asks the OS for its per-user temporary directory, checks its resolved location, ownership and permissions, and allocates a uniquely claimed child. It cleans its own fixture and build scratch only as the surrounding contexts unwind after the synchronous suite subprocess returns. No preexisting user's fixture directory is selected for cleanup. Abrupt termination can leave owned synthetic scratch behind. The path checks and cleanup do not claim protection against a malicious same-user process racing filesystem operations.
- Nonzero suite exit stops subsequent checks and returns failure; missing prerequisites or setup errors return a separate failure code. Earlier check groups and their order are retained. Python and Deno still have the write-restricted profile; Swift continues with network denial but without OS write confinement, as documented. Reads are not confined and execution requires trusted repository source.
- The implementer reports a successful real `make foundation-check` run, recorded in `/tmp/wl-productdata-foundation-frozen.log`, including 27 ProductCore, 3 ProductDesign, 30 ProductData and 17 backend tests. This reviewer inspected the source, hashes, and implementation log; this is not independent tester evidence.

The separate tester should exercise actual suite success and failure, dependency-graph tampering, temporary cleanup, and the existing groups on the frozen files. Physical iPhone checks and real-data integration remain open.
