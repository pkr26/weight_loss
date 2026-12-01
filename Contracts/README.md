# Shared service contract fixtures

Version `0.4.0` is a proposed fixture profile pending independent engineering review. It retains the timestamp clarification in [D042](../docs/decisions.md) and unique decoded JSON member rules under D043. D044 permits an absent fast-end reason; a present reason must be a known string and explicit null is invalid. D032 preserves the earlier `0.1.0` review history. The canonical specification remains [data and sync](../docs/data-and-sync.md). These files do not implement a gateway, database migration or authorization enforcement.

The [v1 manifest](v1/manifest.json) declares nineteen synthetic fixtures against [JSON Schema definitions](v1/service.schema.json). The [OpenAPI subset](v1/openapi.json) describes only the consent route; its empty server list deliberately identifies no deployed endpoint.

The profile covers command envelopes and the selected `fast.end` payload; revision versus predecessor preconditions; accepted, conflicting, erased-retry and rejected per-command push results; safe error envelopes; and disclosure-bound consent request/receipt shapes. Each fast-end fixture and its corresponding retry fixture are byte-identical. The schema permits envelope-only validation for other canonical command names, but **their payloads are not validated or frozen**. Result snapshots remain aggregate-schema placeholders. Do not use the envelope schema or this offline harness to authorize or accept production commands.

Future Swift/TypeScript/database tests must consume these same fixtures, then add full aggregate schemas and application semantics. Python validation alone establishes no cross-runtime compatibility, session revocation, ownership, consent authorization, clinical eligibility, outbox transaction, retry idempotency, deletion suppression or distributed conflict behavior.

Run from the project root:

```sh
python3 scripts/validate_contracts.py
python3 -m unittest discover -s scripts/tests -p 'test_validate_contracts.py' -v
```

Raw JSON must reject duplicate decoded member names at every object depth, including escaped-equivalent spellings, non-JSON numeric constants, and fractional or exponent numeric tokens that overflow binary64 to a non-finite value. Plain integer tokens are limited to 1,024 decimal digits, excluding a leading minus; endpoint schemas impose their own field-specific bounds. Unpaired UTF-16 surrogate escapes are invalid in all strings and keys. This rule applies before schema validation; JSON Schema cannot detect duplicate members after parsing. The future gateway must enforce the same rule at raw ingress. This offline harness is not a gateway.

The standard-library harness implements a closed subset of JSON Schema keywords used here. Unsupported keywords, value forms, types, formats, complex constants/enums and reference siblings fail; only local `$defs` references are resolved. Schema and fixture files must resolve to regular files inside the selected suite, including through symlinks. It does not claim to implement the full JSON Schema standard. Exact Python integer/boolean types preserve the wire distinction; IDs are lowercase UUIDv4, instants contain exactly three UTC fractional digits and valid calendar dates, and revisions stay in Int64 range. Date-time format validation is mandatory in addition to the pattern: the pattern alone cannot validate calendar dates. Diagnostics show schema paths and keyword names, never rejected document values.

Fixtures are illustrative and contain no real records or credentials. An ID, matching schema, supplied owner or consent boolean is never permission. Server handling must derive owner from a verified JWT, check its live signed session, active account/current generation, object ownership, current disclosure/policy-bound purposes and replay/erasure fences before reading or writing private data. Local-only medication mode is absent from the remote command-enum schema and is never a sync command.

`already_applied` after erasure contains only the content-free replay/tombstone facts. Its schema rejects old snapshots, food descriptions and other extra fields. A conflict snapshot is a current-authorized view, never another account's record. A batch HTTP 200 must still inspect each per-command status; failed predecessors do not acknowledge dependents. A lost response reuses the original CommandID and exact envelope; changing content creates a new action with a new ID.

Consent requests bind immutable disclosure IDs/versions/hashes and optional processing-policy references. The schema validates their shape only. The service must enforce `cloud_sync` plus the relevant separate imported-health/journal/medication grant, `cloud_ai` plus photo processing where applicable, exact category/purpose/recipient bindings, revocation and current policy on every dispatch/retry/result access. A syntactically valid consent receipt cannot create a grant.

The accepted-result field profile proposes `command_id`, `aggregate_id`, `server_revision`, `commit_seq`, and `snapshot`; the erased-retry profile substitutes `tombstone`. Conflict uses `reason`, current `server_revision`/`snapshot`, and unique `conflicting_record_ids`. These snake_case names make the existing canonical prose executable. Independent review must accept this profile before consumers freeze it; it is not a complete API/schema freeze.
