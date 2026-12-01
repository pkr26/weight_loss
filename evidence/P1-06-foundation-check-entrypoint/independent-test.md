# P1-06 offline foundation entrypoint: independent test

**Verdict: GREEN for the bounded local entrypoint.** Tested November 30, 2026 by `/root/tester_resume`, separately from the implementer and source reviewer, against the frozen reviewed files. Exact final hashes are below.

A real `python3 scripts/check_foundation.py` run completed with exit 0 using the pinned local Deno cache and Xcode 27.2 / Apple Swift 6.4.2. It passed plan structure validation, 17 synthetic contract fixtures, 45 contract-negative tests, 10 entrypoint guard tests, 27 ProductCore tests, 3 ProductDesign tests, and 17 Deno tests. The retained [real-run log](independent-fixtures/real.log) records the results. `make -n foundation-check` produced `/usr/bin/python3 -I -B scripts/check_foundation.py`.

Independent checks additionally established:

- A [mock-driven test](independent-fixtures/independent_check.py) exercised each of the seven check groups as the first failure. Every case returned 1 and stopped before later groups. The success path ran all groups; wrong Xcode, Swift or Deno versions and an unexpected Swift dependency returned 2 before any group. Mutating each of the four tool/Deno lock metadata files was rejected. Injected environment-secret canaries were not inherited by mocked child processes or printed. [Output](independent-fixtures/mocks.log).
- Real runs with a missing Deno path, an empty cache, a modified cached JOSE file, and a cache containing a symlink each returned exit 2 with a generic prerequisite error before running suites. Their logs are in `independent-fixtures/`. Only disposable cache copies were altered.
- An [independent archive verifier](independent-fixtures/archive_probe.py) recomputed the npm archive's SHA-512 SRI from the retained archive, compared each of its 80 package files against the local cache, and reproduced tree SHA-256 `ef9938dfaf7909e3ea0f7477c66e8aced6cb00e3a187fc93ac42453b37fc1013`. [Output](independent-fixtures/archive.log). This verifies byte identity, not package or publisher safety.
- Actual macOS sandbox probes launched both [Python](independent-fixtures/sandbox_probe.py) and [Deno with broad runtime permissions](independent-fixtures/sandbox_deno_probe.py). Each could write inside its own scratch directory but was denied a write outside scratch and a TCP connection to a disposable loopback listener; the listener received no connection. [Python output](independent-fixtures/sandbox-python.log), [Deno output](independent-fixtures/sandbox-deno.log).
- A separate [Swift-profile scope probe](independent-fixtures/swift-scope-probe.py) confirmed that `restrict_writes=False` still denied the same loopback connection but allowed a write to a test-owned file outside scratch, which was then removed. This matches the documented limitation: Swift suite processes are network-denied, but their writes are **not** OS-confined. This was a controlled profile probe, not a claim that Swift tools made no other writes. All profiles allow filesystem reads, so only trusted repository source should be run.

The tester first encountered errors in its own draft mock and Python socket-timeout probes; those harness errors were corrected before the retained passing runs. No implementation files were changed by the tester.

| Frozen file | SHA-256 |
| --- | --- |
| `scripts/check_foundation.py` | `e441f34a21d4743d6a1746a51af2b1aa199f64eabf9c6747897cbb5ed1651eda` |
| `scripts/tests/test_check_foundation.py` | `2531f1ae10af51910b3f7c5008e379a792aad36ba60e3e578ca6fc2db76b33b7` |
| `scripts/README-foundation.md` | `3d76f31169d67d1a0abb79d87350c89e3fb3e1bed45bef9c4f04a8f2a5a66bf9` |
| `Makefile` | `11e50b6b176411fb9551eb44005b70633508c50e6fd5ab64e440159575e1d554` |
| `backend/deno.json` | `24ba2eb5ba7a395669c92990e18cf8b10486c26a83da946c116f368ee7d3900a` |
| `backend/deno.lock` | `8d1805f71c09e87e612eee1b585055773e765a0bc5ee861bb892964bafcac92e` |
| `config/prototype-tools.lock.json` | `2a048d487d85f93b0ade33ac70b3e71da25d1c3f740935f957071357cf422934` |
| `config/toolchain.P0-apple-ci.json` | `84a1bcd9accddc17beca60b06b1c14839d16936f4ffd543be42ccf70c767ecc8` |
| `evidence/P1-06-foundation-check-entrypoint/jose-6.2.18.tgz` | `74f10b4021f84c0f926bcdd9fac19baf37bb6e555692fd8a106abade3ba39204` |

Reproduction of the independent probes from the repo root requires the locally installed pinned tools and prepopulated cache:

```sh
python3 scripts/check_foundation.py
FOUNDATION_SOURCE_ROOT="$PWD" python3 evidence/P1-06-foundation-check-entrypoint/independent-fixtures/independent_check.py
FOUNDATION_SOURCE_ROOT="$PWD" python3 evidence/P1-06-foundation-check-entrypoint/independent-fixtures/archive_probe.py
FOUNDATION_SOURCE_ROOT="$PWD" python3 evidence/P1-06-foundation-check-entrypoint/independent-fixtures/sandbox_probe.py
FOUNDATION_SOURCE_ROOT="$PWD" python3 evidence/P1-06-foundation-check-entrypoint/independent-fixtures/sandbox_deno_probe.py
FOUNDATION_SOURCE_ROOT="$PWD" python3 evidence/P1-06-foundation-check-entrypoint/independent-fixtures/swift-scope-probe.py
```

The sandbox probes use disposable localhost listeners and test-owned `/private/tmp` files; they make no external connection. Their paths and the local JOSE cache location are specific to this Mac and may need adjustment on another host. The empty/tampered-cache runs use scratch-only copies and never alter the retained original cache.

This does not verify CI on another host, real clean-checkout tool installation, app UI, device behavior, database integration, authorization, mutation coverage, clinical readiness or completion of P1.
