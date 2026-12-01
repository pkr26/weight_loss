# Independent review: optional fast-end reason contract

**Verdict: GREEN for proposed fixture profile 0.4.0 and the reviewed Swift/Python changes.** Separate independent testing remains required. This is not a deployed API, runtime authorization, synchronization or phase gate.

## Reviewed revision and SHA-256

- `Contracts/README.md`: `8589508a9e63f6a18d59189acd43d0ebd1794e31d089fcc72dd29476eb69a9ef`
- `Contracts/v1/manifest.json`: `6cdeb898725c20ffd9be46dc01882f48ccb2aa98b539426ccbbd975023b3c894`
- `Contracts/v1/openapi.json`: `4f24b26bd08762bb3175e7684f98064d7657a1b6adf4675136b64a1978c5d167`
- `Contracts/v1/service.schema.json`: `c56aabef700fd135093f740f8b1d2885ebda5dc177b46d81c5579df11620c661`
- The two canonical `Contracts/v1/fixtures/fast-end-no-reason*.json` files and their two corresponding `frontend/Packages/ProductCore/Tests/DomainTypesTests/Fixtures/` copies each have SHA-256 `7d97e27495ed3c2566afe56bc619e4e2a9718507ad9aebbdc7bade91d49999c0`.
- `frontend/Packages/ProductCore/Sources/DomainTypes/FastEndCommand.swift`: `d83b9c6b3f46bd950137d0ab080d354149696af91c5f46ccb2f7967a25868201`
- `frontend/Packages/ProductCore/Sources/FastingDomain/FastingSession.swift`: `c5f2b836f2a2910cd1533e37a5fb66eca687ef190fa8e7e1eb922b9203e98ec5`
- `frontend/Packages/ProductCore/Tests/DomainTypesTests/FastEndCommandTests.swift`: `f3767ce9910c05de1983b0166dfaacc43ef3f981aa4e31eca99a1c7e7dcc2667`
- `frontend/Packages/ProductCore/Tests/FastingDomainTests/FastingSessionTests.swift`: `55dcf683b38066841de6e1195dd46ea8e3047269fd1080d7c82fc2c484858a9a`
- `scripts/check_fixture_parity.py`: `578c3ae3352820708bbfa063f6e80267670dd475f9c8d496ede4f827d59b673e`
- `scripts/tests/test_fixture_parity.py`: `77bacd33fe347433694478722178fd7e79b2738b3157e07addcf45edfe1e1ae7`
- `scripts/validate_contracts.py`: `dd222ce139dab83f4371c052e3e1b3d0e4311e08dab9910095da6251d92536d5`
- `scripts/tests/test_validate_contracts.py`: `eba01afbb7e0b1c2c42031147b93a83c7a1252a236d4308ec2c89d51f01f1fbe`
- `scripts/README-foundation.md`: `972ad69cd1ff42ef0648abf5b09f6061ed415037d7c381275369a8ecc0089d99`
- `docs/decisions.md`: `e151f9ed3816dddf2635d62749f827605d836d17bd395eccffb0df48dfe11dee`

## Findings

- The schema still requires `end_at`; `end_reason` may be absent, but when present its value must be one of the existing enum strings. Explicit null, invalid types and unknown values remain rejected. Existing valid reason-bearing inputs remain valid. The Swift decoder distinguishes absence from present null using `contains` plus a nonoptional decode, and encoding omits nil; it does not invent a reason. The raw JSON duplicate-member protections remain in use.
- The two no-reason synthetic fixtures are separate from existing reason-bearing fixtures and use byte-identical retries. Both are bundled in the Swift test target; the parity guard compares all five named resources to canonical bytes. The Python fixture suite also checks retry byte identity. This is fixture/replay-shape evidence, not a running idempotency or authorization service.
- D044 records proposed profile 0.4.0 while the command schema version remains 1. Additive acceptance by new readers does not mean old strict readers accept new reason-free payloads; rollout requires coordinated capability support. The Swift property is now optional: existing initializer calls with a reason remain valid, but source readers assuming a nonoptional value must adapt. No deployed API or real-record migration is asserted.
- The implementer reports 43/43 full ProductCore tests on host and iOS simulator, 47 Python contract tests, successful fixture parity and full offline foundation checks, and a watchOS simulator Release build. The reviewer inspected schema, Swift decoder/encoder, fixtures, decisions, hashes and log summaries; independent tester verification is still required.

The change does not implement persistence, actual synchronization, server authorization, clinical policy, or the UI stop flow. Future integration must preserve a user's safe local stop without inventing a reason.
