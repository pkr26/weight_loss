# Independent test: P1-04 backend raw JSON boundary

**Result: GREEN for the tested offline raw parser and cross-runtime contract cases.**  
Date: 2026-11-29. Tester: independent agent `/root/tester`.

The backend, proposed v0.3.0 contracts, Python validator/tests, ProductCore and
relevant documentation were frozen in a fresh copy. All 39 snapshot files
matched the workspace after testing, including the exact hashes in the separate
security review. SHA-256:

```text
da9aab18270f823b96cee9fff4edb544833c687cb18746094c0a524b9a3a8c11 backend/README.md
1b2042e9f2481dd5a327aef46869be5d3edd4e63b614b62f69e9e7365e98b1e4 backend/supabase/functions/_shared/README.md
7126edf1c495ff8becb23950806151808fab1cc4730048f6cbcb33e7a8a613f0 backend/supabase/functions/_shared/raw_json.ts
cf7162b7aee4cda390e958067a1ca099f3d81bd5151d36a01013c085caee6b9f backend/supabase/functions/_shared/raw_json_test.ts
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
79730239beb027dab9ff55281e32a3ea61db0898d185dedf3456ece01681e63f scripts/tests/test_validate_contracts.py
1bbaa6b6701a8abdac1431987559e98f976248844aa09a190fc07ebca3997dc0 scripts/validate_contracts.py
6c123cabaccbe5924d15d9bf7cb8716f19bcb9101d00686d181939b729614623 docs/data-and-sync.md
8cc70a2af3d3802ea25eccc83198bc27f46d62995cefc823e4da38b8e48937cc docs/decisions.md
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
243e88319284387309cd823f878eaa170ebe29d44c4be3a5f2fcf6cb7c1d4bcc Contracts/README.md
```

Environment: pinned Deno 2.9.8 (V8 15.0.245.2, TypeScript 6.0.3), Python 3.9.6,
Apple Swift 6.4.2 on macOS. No network imports were needed. Commands (`$workdir`
is a fresh temporary directory, resolved to its physical path on macOS):

```sh
rsync -a backend/ "$workdir/backend/"
rsync -a Contracts/v1/ "$workdir/Contracts/v1/"
rsync -a --exclude '.build' frontend/Packages/ProductCore/ "$workdir/ProductCore/"
# Copy the workspace validator and validator tests to $workdir/scripts/.
# Copy final/independent_raw_json_test.ts, raw-matrix.json and cases/ beside
# raw_json.ts in the copied backend. Copy the independent Swift tests to the
# copied ProductCore test directory and update their absolute fixture paths.
workdir=$(cd "$workdir" && pwd -P)
deno_tool=/Users/tim/Library/Caches/weight-loss-dev-tools/deno/v2.9.8/unpacked/deno
cd "$workdir"
"$deno_tool" check --no-config --cached-only backend/supabase/functions/_shared/raw_json.ts backend/supabase/functions/_shared/raw_json_test.ts backend/supabase/functions/_shared/independent_raw_json_test.ts
"$deno_tool" test --no-config --cached-only --no-prompt --allow-read="$workdir" backend/supabase/functions/_shared/raw_json_test.ts backend/supabase/functions/_shared/independent_raw_json_test.ts
python3 prepare.py
python3 -m unittest discover -s scripts/tests -p test_validate_contracts.py
cd "$workdir/ProductCore"
FAST_END_FIXTURE_DIRECTORY="$workdir/Contracts/v1/fixtures" swift test --scratch-path "$workdir/swiftbuild"
```

Results:

- Pinned offline Deno type-check passed and all 12 Deno tests passed: 7 authored
  and 5 independent. An initial harness run used the `/tmp` symlink in Deno's
  read permission and failed to read files resolved under `/private/tmp`; the
  corrected physical-path permission above passed. No product change was made.
- The independent Python/Deno raw matrix contained 191 byte inputs: 155 valid
  and 36 invalid under the tested rules and Deno's provisional bounds. It
  covers duplicate and escaped-equivalent member names, duplicates inside
  arrays, valid surrogate pairs, lone high/low surrogates, invalid UTF-8,
  malformed syntax, secret canaries, non-finite/exponent overflow and
  Unicode scalar identity. Python's raw parser accepts the four deliberately
  over-depth inputs before schema validation, while Deno rejects them under
  its separate depth bound; expected results document that distinction.
- Positive and negative plain integers of 1,024 digits were accepted by Python
  and Deno; 1,025 were rejected. Deno retained exact immutable lexemes for
  310- and 1,024-digit numbers, 2^53+1, Int64.max, signs, decimal and exponent
  spellings, without conversion to a JavaScript number. Int64.max remained
  valid for the existing fast-end revision; Int64.max+1 and 1,024/1,025-digit
  revisions were rejected by the Swift command schema. Non-finite exponent
  tokens were rejected separately from the plain-integer policy.
- Deno checked the exact 512 KiB byte boundary, including multibyte UTF-8,
  and root-relative nesting depths 64/65. It returned null-prototype objects,
  contained `__proto__` and `constructor` keys without prototype mutation,
  rejected invalid input types and invalid UTF-8, and did not expose the
  synthetic secret through tested error message, stack or serialized error.
  Its parser limit applies after a caller supplies the byte buffer.
- Python passed 45 validator tests and all 17 fixtures. Because this host has
  Python 3.9.6 without `sys.set_int_max_str_digits`, the independent test
  simulated a 640-digit built-in integer-conversion cap at the module seam;
  a 1,024-digit token still parsed using chunks no larger than 9 digits.
  This is **not** a real Python 3.11+ configured-limit execution.
- Swift passed 29 tests, including the previous independent fast-end matrix
  and new revision/surrogate checks against the updated profile. This verifies
  the existing command boundary only, not general equivalence of the Swift
  scanner and the Deno parser at all raw JSON depths or body sizes.
- Independent scripts, test inputs, Deno output and Swift test source are in
  `final/`. Earlier cross-runtime diagnostic cases are preserved under the
  P1-02 fast-end evidence directory.

Limitations: This standalone parser is not a running gateway, streaming HTTP
body guard, endpoint schema, authentication, authorization, persistence or
production security validation. Deno's byte/depth limits are provisional
infrastructure bounds, not deployed endpoint guarantees. Future consumers must
validate number form and field bounds before conversion. An actual Python
3.11+ low-limit run, physical-device tests, full security suite and phase
acceptance remain unverified.
