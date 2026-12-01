# P1-04 backend raw JSON: independent security review

**Current result: GREEN for the bounded corrected revision below.** The initial review requested changes pending integer-bound verification; that history and its hashes are retained. This reviewer did not execute the parser or tests.

The backend parser retains numeric lexemes, including Int64 values and decimal/exponent spelling, without converting them to lossy JavaScript numbers. It compares decoded object names without Unicode normalization, rejects escaped-equivalent duplicates, checks unpaired surrogates and invalid UTF-8, uses null-prototype object results, limits input bytes and nesting, and emits a generic parse error. The proposed documentation correctly describes these as provisional parser bounds and does not claim gateway authentication, authorization or deployment.

The Python fixture parser uses the default `json.loads` integer conversion. Python 3.11 and later commonly impose a 4,300-digit integer conversion ceiling; the Deno parser currently retains longer integer lexemes up to its body limit. Independent testing must establish the actual behavior and safe diagnostics. If confirmed, reconcile and document the raw-wire policy or bounded representations across runtimes before claiming full parity. This distinction does not change the fast-end schema's separate Int64 field limit.

The parser is not itself an HTTP streaming size guard, schema validator, authentication or authorization boundary. Future consumers must validate numeric form, bounds and precision and enforce request limits before buffering. Existing P0 mutation evidence must be refreshed when its inputs change.

| File | Reviewed SHA-256 |
| --- | --- |
| `backend/supabase/functions/_shared/raw_json.ts` | `14ddfa4c5e70935f3938cc7e318ffa855e0151bc8d2503afbfc8cd0a3dd93618` |
| `backend/supabase/functions/_shared/raw_json_test.ts` | `36bab8090c6dd729e7f570e31e71a0d9a55393cd60cef011267f3b9a8516804c` |
| `backend/supabase/functions/_shared/README.md` | `891d622cca59a4541e37639c0af609ca6e026917d54a04cc7d601eda4604e3dc` |
| `scripts/validate_contracts.py` | `91d1e0dec2cf5a22ef1ac7d11f0e935525a43d119e33f9610d14d3d9aa54847a` |
| `scripts/tests/test_validate_contracts.py` | `07e8f28b30d71567f8cd5308539d8114d942e9d0f2a88553324ac34845aa3754` |
| `Contracts/README.md` | `f80859af4a15af78f97bbd661d06eb3972e911bbd999eb42228922087d628556` |
| `docs/decisions.md` | `c7b3d4734273d98c6002bedfb1fc3475bceb1e60ade3fd581c60a813fde5d824` |
| `docs/data-and-sync.md` | `acd96ca1cc0dbdc722af21f95ffdeca231082f5854c2a65e0c081834bb4e8996` |
| `Contracts/v1/manifest.json` | `0cf9c837eaccd01571c4de477fc66d3dc4cfe35fb234882bb654151bdbd295b7` |
| `Contracts/v1/openapi.json` | `ee84afbf948338ecf0f78bed8354074fd22b25efd25e595e70e9fe1749bca3dd` |
| `Contracts/v1/service.schema.json` | `01192aa2f9de22d5dae4a422661df146cc8f60a2ba974b0cd0ff5c5986bb373a` |

## Integer-bound and Unicode re-review

The revised proposed raw-wire profile sets a 1,024-digit limit for plain integers, excluding a minus sign; individual endpoint schemas still impose their own bounds. The Deno parser enforces this while retaining numeric lexemes. Python enforces the same limit and converts bounded integers in small chunks, avoiding dependence on configurable interpreter integer-string limits. Both source test suites cover positive and negative boundary cases. The Python and Deno source also reject unpaired surrogates and preserve the distinction between scalar-distinct member names; valid escaped-equivalent duplicate names are rejected. Errors do not intentionally include rejected content.

This is a source review, not a passing test result. The independent tester must execute the exact revision, verify both boundaries and cross-runtime malformed/Unicode/number cases, and inspect error redaction. The Deno parser remains a standalone utility: no gateway, HTTP stream limit, endpoint schema, authentication or authorization is verified. Provisional parser byte/depth limits are not endpoint contracts. A future integration must validate numeric tokens before conversion and implement its own stream-level size guard. Refreshed mutation evidence remains open.

| File | Corrected reviewed SHA-256 |
| --- | --- |
| `backend/supabase/functions/_shared/raw_json.ts` | `7126edf1c495ff8becb23950806151808fab1cc4730048f6cbcb33e7a8a613f0` |
| `backend/supabase/functions/_shared/raw_json_test.ts` | `cf7162b7aee4cda390e958067a1ca099f3d81bd5151d36a01013c085caee6b9f` |
| `backend/supabase/functions/_shared/README.md` | `1b2042e9f2481dd5a327aef46869be5d3edd4e63b614b62f69e9e7365e98b1e4` |
| `scripts/validate_contracts.py` | `1bbaa6b6701a8abdac1431987559e98f976248844aa09a190fc07ebca3997dc0` |
| `scripts/tests/test_validate_contracts.py` | `79730239beb027dab9ff55281e32a3ea61db0898d185dedf3456ece01681e63f` |
| `Contracts/README.md` | `243e88319284387309cd823f878eaa170ebe29d44c4be3a5f2fcf6cb7c1d4bcc` |
| `docs/decisions.md` | `8cc70a2af3d3802ea25eccc83198bc27f46d62995cefc823e4da38b8e48937cc` |
| `docs/data-and-sync.md` | `6c123cabaccbe5924d15d9bf7cb8716f19bcb9101d00686d181939b729614623` |
| `Contracts/v1/manifest.json` | `0cf9c837eaccd01571c4de477fc66d3dc4cfe35fb234882bb654151bdbd295b7` |
| `Contracts/v1/openapi.json` | `ee84afbf948338ecf0f78bed8354074fd22b25efd25e595e70e9fe1749bca3dd` |
| `Contracts/v1/service.schema.json` | `01192aa2f9de22d5dae4a422661df146cc8f60a2ba974b0cd0ff5c5986bb373a` |
