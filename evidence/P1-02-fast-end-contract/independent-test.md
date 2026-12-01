# Independent test: P1-02 fast-end wire contract

**Result: GREEN for the tested Swift/Python wire contract, duplicate rejection and safe error diagnostics.**  
Date: 2026-11-29. Tester: independent agent `/root/tester`.

A fresh snapshot of ProductCore, proposed v0.3.0 contracts, Python fixture
validator/tests and relevant data/decision documentation was tested. All 34
snapshot files matched the workspace after testing. SHA-256:

```text
45531d6345fb9eb7b6a5fd26ebea63505f3f986b462e138c75b0070a6568737b frontend/Packages/ProductCore/Package.swift
775b7a61587ddf52242cfcdeaed26932983e034f69fdda614b5153ddff44be6f frontend/Packages/ProductCore/Sources/DomainTypes/Clock.swift
d6ca9e6c5c2207bfcc81b44a970949b6db3d8fa8125a9b13b4dbd760741b4c90 frontend/Packages/ProductCore/Sources/DomainTypes/FastEndCommand.swift
a637d8fb35097a642b91bec3c3563090ee7e363121d1cd016d4c72fbc326bfec frontend/Packages/ProductCore/Sources/DomainTypes/Identifiers.swift
2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f frontend/Packages/ProductCore/Sources/DomainTypes/Instant.swift
e16bac641f04afc1617079e5484fd95cb3570d439ab014f6dd5db5656d696342 frontend/Packages/ProductCore/Sources/DomainTypes/Quantity.swift
34a10a6ea970bdebf3272ce9267d6b24304b9129d08d3e1ee44daf628123726f frontend/Packages/ProductCore/Tests/DomainTypesTests/FastEndCommandTests.swift
70e406f7e44bfec1d2256a2d7d9fdc1eb9ba0196414651760c26e2bdc0521de3 frontend/Packages/ProductCore/Tests/DomainTypesTests/IdentifierTests.swift
3916a276e07183934e8f0b1db42a45fe3020914c59f0e02a9ad14a91dc631b40 frontend/Packages/ProductCore/Tests/DomainTypesTests/InstantTests.swift
958b40e27902b87b30a0c8c52de4131abde885760d963f72f2809d96c2ce1b3d frontend/Packages/ProductCore/Tests/DomainTypesTests/QuantityTests.swift
82c14e6405798149130c8b494bd87c89e5c53466ad1721000bb46df119559c77 Contracts/v1/fixtures/accepted.json
0f0ec2f67b6869f48cc271c5913218fab95216dd465c14ee661465dfe0fe667d Contracts/v1/fixtures/account-unavailable.json
ad6fcb30fc794b7c330f875b2a5f0d7e0130aa5389fd343163cac33becf8b9a0 Contracts/v1/fixtures/already-applied.json
f67b3938972fcd88c4a6bdaf219cc6a2f22e7132c7750e13ac2752f7154d014e Contracts/v1/fixtures/blocked-dependency.json
df7673d2fc60827f2110f4b54bbe260453a8f47ebf4745b7a87df2e6d1f75602 Contracts/v1/fixtures/conflict.json
f02e27a8a72920f4f7b1059bd836de7171254654aff4d25492f4e75bed28d0b1 Contracts/v1/fixtures/consent-grant.json
0bcaae3612843c5c826505bfbaf49b0c38d4384b39c8fb523a0d10ba4036f8e0 Contracts/v1/fixtures/consent-receipt.json
dd1bf5492449219b8ea081691b1134be656b2fa05e19763da092ad52f8501261 Contracts/v1/fixtures/consent-required.json
032647b87f8abacf1303acbe586fbf358e0bfde441a42112ee43e000ed1cd952 Contracts/v1/fixtures/consent-revoke.json
297b39a88eaa50b72d2ea6c517faf110efeeb1dc767ae615c1b2640e5a93066e Contracts/v1/fixtures/erased-retry.json
dfe0bba8749f41b54c6b6bbb0248fe61b5744ae871f4c6fcc0c0c433f7b2bd0a Contracts/v1/fixtures/fast-end-identical-retry.json
0f505ac4efc021cf35044609a20d45a2c883c714f6c25e4bd04c192b2a60ce1c Contracts/v1/fixtures/fast-end-local-dependency.json
dfe0bba8749f41b54c6b6bbb0248fe61b5744ae871f4c6fcc0c0c433f7b2bd0a Contracts/v1/fixtures/fast-end.json
1cc1a06ec4e84877e869ab2d29e9b6f7233b988fac7467f1c96613d95e0c81e6 Contracts/v1/fixtures/generation-mismatch.json
fe69cd2eef3dca682f768c5b7022a3e563e29a0fac87d704e9b92fc7c1ccb7f0 Contracts/v1/fixtures/invalid.json
2762f237598faa83970cf0ab2ac1a08a5276727c40269f138c0d13a355680732 Contracts/v1/fixtures/safe-denied-error.json
e2eede87704814db62181312c64d1e60bb6e9815f979eb2668f8056abf0762e2 Contracts/v1/fixtures/safe-retryable-error.json
0cf9c837eaccd01571c4de477fc66d3dc4cfe35fb234882bb654151bdbd295b7 Contracts/v1/manifest.json
ee84afbf948338ecf0f78bed8354074fd22b25efd25e595e70e9fe1749bca3dd Contracts/v1/openapi.json
01192aa2f9de22d5dae4a422661df146cc8f60a2ba974b0cd0ff5c5986bb373a Contracts/v1/service.schema.json
8342752d580efa7f03b4da24c269d67c7178f770b6aaadd58ff85207a3fa2bac scripts/tests/test_validate_contracts.py
93fd20615fe1ec3590a122e6188cbfaeb259948c4a7cc6b4722a7b6d68693501 scripts/validate_contracts.py
91bb885ad86750178920a38c6396ee90161e53bae5df00146fc32c3f91c3680f docs/data-and-sync.md
b9848a0f2a257ebca1d1087103fc72648531f595a73c633372c7e7ad888a9d88 docs/decisions.md
```

Environment: Apple Swift 6.4.2, Xcode 27.2, macOS host and Python 3 standard
library. Commands (`$workdir` is a fresh temporary directory):

```sh
rsync -a --exclude '.build' frontend/Packages/ProductCore/ "$workdir/package/"
rsync -a Contracts/v1/ "$workdir/Contracts/v1/"
# Copy scripts/validate_contracts.py and scripts/tests/test_validate_contracts.py
# to corresponding paths. Copy final/cases/, final/manifest.json, python-check.py
# and IndependentFastEndTests.swift from this evidence directory; update the
# absolute $workdir in the Swift test and put it in package/Tests/DomainTypesTests/.
cd "$workdir/package"
FAST_END_FIXTURE_DIRECTORY="$workdir/Contracts/v1/fixtures" swift test --scratch-path "$workdir/build"
xcodebuild -scheme ProductCore -destination 'generic/platform=iOS Simulator' -derivedDataPath "$workdir/IOSDerived" CODE_SIGNING_ALLOWED=NO clean build
cd "$workdir"
python3 python-check.py
python3 -m unittest discover -s scripts/tests -p test_validate_contracts.py
```

Results:

- Swift test passed 27 cases (23 package tests and 4 independent tests), and
  the clean generic iOS simulator build exited 0. Python passed 43 validator
  tests and validated all 17 fixtures. Proposed manifest, OpenAPI version and
  schema identify 0.3.0.
- Independent Swift and Python tests agreed on final fast-end acceptance for
  183 retained raw inputs: actual revision/dependency fixtures, missing and
  unknown keys at every object level, type and fixed-value errors, reasons,
  int64 boundaries, float/exponent encodings, malformed UUIDs, timestamps,
  non-finite/overflow numbers, invalid UTF-8, duplicate names in either order,
  and escaped-equivalent names. Valid commands encoded and round-tripped to
  the same parsed object. The generic JSONDecoder and a spoofed userInfo value
  could not bypass the strict public wire entry point.
- Direct independent checks of the internal Swift key scanner confirmed that
  escaped spellings of the same decoded name, duplicates in nested arrays and
  a literal/escaped surrogate-pair duplicate are rejected; composed `é` and
  scalar-distinct decomposed `e` plus combining acute remain distinct, matching
  Python raw parsing. Swift's fast-end scanner additionally rejects excessive
  nesting; in this envelope the 60/62-array test inputs passed its scanner,
  while 63/64/128 were rejected. Python raw parsing accepts those structures,
  but the fast-end schema rejects all of them. This is a decoder-specific
  bound, not a claim of a globally equivalent raw JSON depth policy.
- Swift error description, localizedDescription and NSError userInfo did not
  expose the synthetic canary for the tested invalid values and raw bytes;
  direct reason/payload decoding errors were also checked. Python parsing and
  schema diagnostics did not expose the canary through tested str/repr/formatted
  exception output or cause/context; invalid UTF-8 and malformed JSON errors
  retained neither a cause nor context. These checks do not inspect arbitrary
  process memory or traceback-frame locals.
- Exact cases, manifest, test source, per-case Swift output and Python checker
  are in `final/`. Earlier duplicate-key, Unicode/error-sanitization and UTF-8
  diagnostic evidence is retained under `diagnostic/`, `diagnostic-strict/`
  and `diagnostic-utf8/`; those earlier revisions are not green.

Limitations: No running gateway, authorization, persistence, idempotency, retry
hash, sync, clinical validation or device runtime was exercised. The strict
Python helper is a fixture/ingress reference and does not itself constitute a
production service. This does not establish full P1 or security acceptance.
