# P1-02 bundle contract fixtures: independent test

**Verdict: GREEN for the reviewed test-fixture packaging and parity guard.** The previously failing full ProductCore iOS simulator suite now passes without a fixture-directory override. This is not a phase, UI, physical-device or production-security gate.

The independent tester used Xcode 27.2 (27B52), Apple Swift 6.4.2 and a newly created iPhone 17e simulator running iOS 27.2. Reviewed files were copied to a scratch package; these hashes matched the review before and after testing:

| File | SHA-256 |
| --- | --- |
| `ProductCore/Package.swift` | `9808715f9ccd32b263c2d07e0b6234b030da77f9a9d63f4dc8f6775101ea871a` |
| `ProductCore/Tests/DomainTypesTests/FastEndCommandTests.swift` | `653199707c9a69b7c97d8231d6c44ec6081d06270f29d49aac030a48de6aec03` |
| `scripts/check_fixture_parity.py` | `31671b97b2c118d2448565cff441f5e06425088273ea2f3719c5c8963be260ce` |
| `scripts/tests/test_fixture_parity.py` | `cb56b78f086e4eb7975fa6e532c6ec66ae96fcccec952a0988bc1dfac922a874` |
| `scripts/check_foundation.py` | `3c3da4c2f99d99dba80aedfc832cc0069f07d251d325f851d5777d77ff1caa5f` |
| `scripts/tests/test_check_foundation.py` | `80a044e34462fc98f7adff28ab9a9b4565b7f24b7b4d1b285b2c581ba5ac1e7e` |
| `scripts/README-foundation.md` | `e89f6bb8139c152ae5f99068f9ffb13d6c1688e2ee7a60a150f656c2bba6b89a` |

The **full iOS simulator ProductCore package suite passed 33/33**, and the **full host suite passed 33/33**, both without `FAST_END_FIXTURE_DIRECTORY`. A separate host run passed all 11 FastEnd tests even when that variable pointed to a nonexistent location, confirming these tests use the bundled resources. This resolves the prior simulator fixture failure for the reviewed revision; its failed evidence remains in the [timer test record](../P3-02-timer-projection/independent-test.md). [iOS summary](independent-fixtures/ios-summary.json), [iOS log](independent-fixtures/ios.log), [host log](independent-fixtures/host.log), [bogus-override test](independent-fixtures/host-bogus-override.log)

An independent audit compared all three canonical files byte-for-byte against the standalone resource bundle and the bundle embedded inside the XCTest product on both host and simulator. All four built bundles contained exactly the three expected files and matched the canonical bytes. The independently observed SHA-256 was `dfe0bba8749f41b54c6b6bbb0248fe61b5744ae871f4c6fcc0c0c433f7b2bd0a` for both `fast-end.json` and `fast-end-identical-retry.json`, and `0f505ac4efc021cf35044609a20d45a2c883c714f6c25e4bd04c192b2a60ce1c` for `fast-end-local-dependency.json`. [Built-resource audit](independent-fixtures/bundle-audit.log)

Against disposable fixture trees, the actual parity CLI accepted the original bytes, then rejected each of the three files when either its canonical or bundled copy had a whitespace-only change that left valid JSON, and when either copy was missing. It also rejected an extra bundled file and symlinks substituted for canonical or bundled files. Restoring the bytes passed again. An actual offline foundation invocation against a disposable repository with a valid-JSON bundled mutation returned **1** at the bundled-parity group and stopped before ProductCore; the real working-tree fixture hashes were unchanged. [Independent parity matrix](independent-fixtures/parity.log), [offline failure summary](independent-fixtures/offline-mutation-summary.log), [offline failure output](independent-fixtures/wl-fixture-independent-offline-failure.log)

The complete real offline foundation check passed, including the new parity guard and guard tests, prior contract tests, ProductCore 33 tests, ProductDesign three tests, ProductData 50 tests and Deno 17 tests. The ProductCore production source tree matched the previously reviewed pre-change timer scratch copy; this fixture change did not alter that tree's decoder or wire implementation. [Offline run](independent-fixtures/offline.log)

The simulator was shut down, deleted and confirmed absent after test processes exited. Reproduction harnesses are the [parity matrix](independent-fixtures/fixture_parity_independent.py), [disposable offline-failure probe](independent-fixtures/fixture_parity_offline_failure.py), and [built-resource audit](independent-fixtures/audit_built_fixture_bundles.py). Update recorded scratch paths before rerunning. No physical iPhone or real user data was used.
