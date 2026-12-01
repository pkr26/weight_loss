# P1-02 fast-end wire contract: independent code review

**Current result: GREEN for the bounded corrected revision recorded below.** The initial review requested changes; its findings and source hashes are retained for history. This reviewer did not execute tests.

The decoder validates number types with `JSONSerialization` and then decodes the original bytes with `JSONDecoder`. Neither pass explicitly rejects duplicate object keys. The independent tester's initial Foundation probe found first-occurrence behavior for tested duplicate keys, whereas Python's JSON parser selects the last occurrence. An envelope with duplicate security-relevant fields can therefore be interpreted differently across runtimes, undermining the strict shared wire contract. Define and enforce a consistent duplicate-key rejection policy at every object depth before treating the inputs as interoperable; test both key orders and nested fields. The independent tester is probing this behavior further.

The nominal types, required and fixed fields, UUID and timestamp wrappers, revision and predecessor alternatives, allowed reasons and unknown-field checks otherwise appear consistent with the reviewed fixture profile. Structural decoding does not establish authorization, persistence, retry hashing, sync or clinical behavior.

| File | Reviewed SHA-256 |
| --- | --- |
| `frontend/Packages/ProductCore/Sources/DomainTypes/FastEndCommand.swift` | `25fbdc56a532a950f73856bec28210a806859121d11edac9c49d542a8aff6c7c` |
| `frontend/Packages/ProductCore/Sources/DomainTypes/Identifiers.swift` | `a637d8fb35097a642b91bec3c3563090ee7e363121d1cd016d4c72fbc326bfec` |
| `frontend/Packages/ProductCore/Sources/DomainTypes/Instant.swift` | `2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f` |
| `frontend/Packages/ProductCore/Tests/DomainTypesTests/FastEndCommandTests.swift` | `2d6986b39c878c0c1d916853fe2423a43ab9bcb0a156ef5b0b154a529fa8b055` |
| `frontend/Packages/ProductCore/Package.swift` | `45531d6345fb9eb7b6a5fd26ebea63505f3f986b462e138c75b0070a6568737b` |
| `Contracts/v1/service.schema.json` | `a9a7ea4c67a17f5863d3734cb44984055716b199505671795f8368e53cbc0448` |

## Corrected combined revision

The proposed 0.3.0 raw-wire policy requires unique decoded member names at every object depth, rejects non-JSON constants and non-finite numeric overflow, and specifies that the future gateway must enforce the rule before validation and processing. It does not claim that a gateway exists. The Python fixture harness accepts raw bytes, rejects malformed UTF-8 and malformed syntax using safe errors, uses `object_pairs_hook` to detect decoded duplicate names recursively, and rejects constants and non-finite floating results. Schema, manifest and fixture ingestion use that parser.

The Swift fast-end entrypoint scans raw JSON object names before the two Foundation parsing passes and compares decoded UTF-8 bytes, preserving the distinction between scalar-distinct Unicode sequences. Escaped-equivalent names are rejected. The scanner applies a 64-level implementation limit; valid objects under this closed fast-end schema are shallow, so the bound does not exclude a valid fast-end shape. Foundation parsing and typed decoding still validate malformed JSON and the closed schema. The public entrypoint and directly decodable payload/reason types replace rejected values and parser details with generic errors. UUID, timestamp, required/fixed fields, revision/predecessor alternatives, account-generation distinction and reason cases remain bounded to the fixture contract.

This is a source review, not evidence that the gateway, authorization, persistence, retry hashing, sync or clinical rules are implemented. The separate tester must establish cross-runtime parity, malformed input and error-redaction behavior on this exact revision. A real gateway still needs its own raw-body size limits and ingress implementation. Changed inputs also require fresh applicable mutation evidence.

| File | Corrected reviewed SHA-256 |
| --- | --- |
| `frontend/Packages/ProductCore/Sources/DomainTypes/FastEndCommand.swift` | `d6ca9e6c5c2207bfcc81b44a970949b6db3d8fa8125a9b13b4dbd760741b4c90` |
| `frontend/Packages/ProductCore/Sources/DomainTypes/Identifiers.swift` | `a637d8fb35097a642b91bec3c3563090ee7e363121d1cd016d4c72fbc326bfec` |
| `frontend/Packages/ProductCore/Sources/DomainTypes/Instant.swift` | `2a1dbf99f6580d652e403f09e06d3a5023b6224a8bc7d1c1db54c753ce071f2f` |
| `frontend/Packages/ProductCore/Tests/DomainTypesTests/FastEndCommandTests.swift` | `34a10a6ea970bdebf3272ce9267d6b24304b9129d08d3e1ee44daf628123726f` |
| `frontend/Packages/ProductCore/Package.swift` | `45531d6345fb9eb7b6a5fd26ebea63505f3f986b462e138c75b0070a6568737b` |
| `scripts/validate_contracts.py` | `93fd20615fe1ec3590a122e6188cbfaeb259948c4a7cc6b4722a7b6d68693501` |
| `scripts/tests/test_validate_contracts.py` | `8342752d580efa7f03b4da24c269d67c7178f770b6aaadd58ff85207a3fa2bac` |
| `Contracts/README.md` | `1390fb811894cf707f5540945a77fed9aa011c8fef879306bba3adedbf25634e` |
| `Contracts/v1/manifest.json` | `0cf9c837eaccd01571c4de477fc66d3dc4cfe35fb234882bb654151bdbd295b7` |
| `Contracts/v1/openapi.json` | `ee84afbf948338ecf0f78bed8354074fd22b25efd25e595e70e9fe1749bca3dd` |
| `Contracts/v1/service.schema.json` | `01192aa2f9de22d5dae4a422661df146cc8f60a2ba974b0cd0ff5c5986bb373a` |
| `docs/decisions.md` | `b9848a0f2a257ebca1d1087103fc72648531f595a73c633372c7e7ad888a9d88` |
| `docs/data-and-sync.md` | `91bb885ad86750178920a38c6396ee90161e53bae5df00146fc32c3f91c3680f` |
