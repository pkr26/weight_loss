# P1-06 offline foundation entrypoint: independent source review

**Result: GREEN for the bounded source revision below.** This is a source
review; a separate tester must independently execute the success and failure
cases.

The entrypoint checks the reviewed Xcode/Swift versions, verifies the pinned
Deno binary digest and exact Deno lock/config, and rejects changed Swift package
dependencies. It copies the pinned JOSE package into temporary storage and
checks all 80 file hashes before running. The reviewer independently read the
retained official archive with network and filesystem writes denied, verified
its SHA-512 against `backend/deno.lock`, and independently recomputed the
80-file tree digest `ef9938dfaf7909e3ea0f7477c66e8aced6cb00e3a187fc93ac42453b37fc1013`.
This establishes consistency with the locked artifact, not library safety.

All child tools run with an explicit reduced environment and OS network-denial
profile. Python and Deno also have scratch-only write restrictions; their
cache/HOME are temporary. The selected Xcode Swift tool and test suite have
network denial and redirected HOME/build/config/cache paths, but no OS write
confinement because the stricter profile prevents the tested Swift build. All
profiles allow reads. Run only trusted repository code; the documentation
accurately states this limitation. Input Deno cache is copied, not modified.

A missing/mismatched prerequisite returns 2, a failing check returns 1 and
stops later groups, and the success message preserves the explicit limits.
Tests use only synthetic data and do not establish simulator UI, physical device,
Postgres integration, gateway authorization, mutation coverage, CI or phase
acceptance. The actual OS sandbox behavior, success run, missing/tampered cache
and failure propagation remain for the independent tester.

| Reviewed file | SHA-256 |
| --- | --- |
| `Makefile` | `11e50b6b176411fb9551eb44005b70633508c50e6fd5ab64e440159575e1d554` |
| `scripts/check_foundation.py` | `e441f34a21d4743d6a1746a51af2b1aa199f64eabf9c6747897cbb5ed1651eda` |
| `scripts/tests/test_check_foundation.py` | `2531f1ae10af51910b3f7c5008e379a792aad36ba60e3e578ca6fc2db76b33b7` |
| `scripts/README-foundation.md` | `3d76f31169d67d1a0abb79d87350c89e3fb3e1bed45bef9c4f04a8f2a5a66bf9` |
| Retained public JOSE archive | `74f10b4021f84c0f926bcdd9fac19baf37bb6e555692fd8a106abade3ba39204` |
