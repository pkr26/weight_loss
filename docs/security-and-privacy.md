# Security and privacy implementation plan

Status: planned controls, not a statement that the app is secure or legally compliant. Original reference register checked October 20, 2026; November 14 scope additions do not revalidate every legal/vendor reference. This document governs the independent iOS app described by the [91-feature parity checklist](../output/zero-feature-parity.json). Every control below requires implementation evidence before its gate can pass.

The launch product is free, with no advertising, subscriptions, health-data sale, behavioral advertising SDKs, or monetization through personal data. The architecture is native SwiftUI, Swift 6, iOS 18+, protected SwiftData, and no CloudKit health storage. Optional free accounts, sync and temporary AI processing use a first-party TypeScript/Deno gateway with Supabase Auth, Postgres and private Storage. Cloud AI, sync and social features require an account; v1 creates no anonymous server accounts. User requests retain the verified user identity through row-level security (RLS). AI providers remain replaceable behind that gateway.

## Ownership and execution rules

| Role | Accountability |
|---|---|
| LEAD | Product/release decisions, task assignment, scope and funding; appoints named human operations and privacy/counsel owners. |
| IOS | Device storage, Keychain, permissions, extensions, Watch, local deletion and network client. |
| BACKEND | Gateway, identity integration, authorization, migrations, sync, consent enforcement, storage, jobs and deletion. |
| SECURITY | Threat model, abuse review, key/access policy, data map and security/privacy evidence; coordinates qualified counsel through LEAD. |
| QA | Independent negative tests and physical-device evidence; verifies fixes rather than accepting implementation assertions. |
| CLINICAL | Qualified review of eligibility, symptoms, nutrition safety, educational claims and AI health guidance. |
| CONTENT | Original editorial inventory, licensing, source provenance, reviewer metadata and content maintenance. |

These are responsibilities for future agents and people, not claims that staff have been appointed. The release owner must assign a named accountable person before production data is accepted. Open jurisdiction, clinical policy and vendor-contract decisions block the affected production capability, not synthetic-data implementation or local prototyping. An implementation agent may complete a control; a second reviewer verifies security-sensitive evidence. Security/privacy exceptions need a written owner, expiration, compensating control and release-owner decision. Cross-account disclosure, secrets in a client, an unconsented AI transfer, or an ineffective deletion fence cannot be waived for public launch.

Use the stable SEC identifiers in issues, pull requests and test reports. A control is complete only when its evidence names the build, environment, schema migration, configuration and reviewer. Screenshots containing real user data are not acceptable evidence; use synthetic fixtures.

## Data flows and trust boundaries

1. Local use: input → validated domain command → protected SwiftData/photo store → local charts, coaching rules and notifications. An account is unnecessary for manual and supported on-device features.
2. Optional sync: explicit category consent → an approved sign-in method → first-party gateway → validated transaction/RLS → account-scoped Postgres records. The response carries a per-account commit cursor. The full free public scope includes Apple, Google and email/password; an internal build may stage providers incrementally.
3. Optional cloud AI: separate AI/photo permission → minimized transient request → gateway validation → approved provider → schema-validated estimate → user review → local record. Persisting that record remotely additionally requires sync consent.
4. Health integrations: the OS or provider supplies only authorized categories. Import, durable cloud sync, AI processing and social sharing are separate permissions.
5. Social features: private health history never becomes a friend-readable dataset. A distinct, minimized sharing projection is created only for the audience and purpose selected by the user.

Trust boundaries exist between app and OS services, app and extensions, device and gateway, gateway and database/storage, gateway and AI/fitness vendors, production and support tools, and account A and account B. A signed request is not evidence that its body, object identifiers or model-generated content is trustworthy.

The first-party gateway must not imply that a third-party AI transfer stays within our company. In sync-off mode, independently consented temporary AI processing may run for a signed-in user, but it must not create durable health history on the server. Anonymous local-only use sends no health payload to a cloud service.

## Threat model and data classification

| Threat | Example | Principal controls |
|---|---|---|
| Account takeover | Stolen refresh token, replayed sign-in, unsafe email linking | SEC-008–010, SEC-014 |
| Broken object authorization | Changing a meal, job, export, media or challenge identifier | SEC-011–013, SEC-030 |
| Gateway bypass | Calling PostgREST directly to skip generation/consent validation | SEC-012, SEC-016 |
| Device disclosure | Unlocked phone, backup, app-switcher image, widget | SEC-004–007, SEC-031 |
| Vendor or operator overreach | Health payload in logs, broad support query, AI training | SEC-014, SEC-021, SEC-024–025 |
| Untrusted files and AI inputs | Decompression bomb, photo text giving instructions, forged callback | SEC-020–023 |
| Data resurrection | Old phone syncs after reset; backup reintroduces deleted records | SEC-016, SEC-027–029 |
| Abuse and cost exhaustion | Repeated AI/image jobs or export generation | SEC-035 |
| Harmful recommendation | Unsupported fasting extension, false metabolic certainty | SEC-023, clinical release review |
| Supply-chain compromise | Malicious SDK/build action, leaked signing credential | SEC-032–034 |

Protect confidentiality, integrity, availability and user control. A compromised unlocked/jailbroken device, a malicious keyboard or a recipient taking a screenshot cannot be perfectly contained. Do not promise that they can. OS protection and optional app lock reduce exposure; server authorization must remain effective even when a modified client bypasses local checks.

| Class | Examples | Default treatment |
|---|---|---|
| Restricted health/content | Fast times, meals/photos, weight, glucose, sleep, activity, mood, journals, eligibility answers, derived scores, medication/course/dose/symptom records and health inferences | Protected local store; no telemetry or shared cache; remote handling only for a selected purpose. |
| Restricted credentials | Session/refresh tokens, vendor OAuth tokens, signing and AI secrets, export capabilities | Keychain or server secret manager; never in SwiftData, logs, URLs or source. |
| Confidential account | Apple subject, email, consent receipts, device/session references, social relationships | Separate minimal account tables with access controls and explicit retention. |
| Confidential operational | Pseudonymous event IDs, security signals, support tickets, deletion receipts | Content-free allowlist, access auditing and bounded retention. Pseudonymous does not mean anonymous. |
| Public | Original educational articles, published challenge definitions, badge art | Versioned/licensed; publishing review; no private values embedded. |

### Medication-data boundary added November 14, 2026

Apply existing restricted-health controls to medication identity, prescribed schedules, dose facts, symptoms and inferred levels. Default storage is local; `medication_sync` is a distinct receipt category and also requires ordinary sync consent. Ordinary AI/photo consent never includes these records. Notification copy is generic by default; no drug/dose/symptom data in widgets, Watch shared state, social links, analytics or operational logs. User-selected medication export is protected and requires preview; mode off and deletion remain distinct. O015 requires qualified audience/symptom/model/regulatory review before real-user medication flows, with no AI prescribing, titration, missed-dose advice or unsupported efficacy claim.

Two-account authorization, purpose withdrawal, historical-payload erasure and restore/stale-device tests must include every new medication aggregate. This addition proposes controls; it supplies no clinical, regulatory or production-security approval.

### Roadmap processing boundaries

The [product roadmap](product-roadmap.md) distinguishes existing-requirement upgrades from candidate R02 recipes, R03 voice/label capture, R04 import/archive restoration, R08 meal planning/groceries and R09 selected reports. Candidate controls below apply when the corresponding workflow is promoted; documenting them does not enable a feature, expand launch scope, authorize a processor or approve a clinical policy. Later translations also need content/territory review. Preserve the existing SEC/ST identifiers and extend their assigned evidence when an approved package adds a data path.

Recipe and meal-plan contents, grocery lists, transcripts, capture media, import staging, report files, completed weekly reviews and any linked inferences are sensitive user content. Give each a purpose, storage location, retention/cleanup rule, source provenance and erasure route under SEC-003 before implementation. An on-device-only new feature cannot silently use cloud fallback. OS microphone authorization is not permission to send audio to a provider; existing AI/photo consent never authorizes audio, medication or HealthKit processing by implication. New purposes/categories/recipients require a reviewed consent-contract extension and immutable disclosure before any transfer. No raw audio is retained by default after the current capture operation.

R10 explanations and R12 data status expose only the current user's permitted record/consent/sync facts. They must distinguish locally committed, queued and remotely acknowledged data, source capture/attempt/success times, and unavailable evidence. They cannot disclose excluded categories through derived text or mistake an export receipt for a recoverable backup. R01/R05/R06/R07 share existing versioned context and eligibility boundaries; a maintenance/non-fasting preference is not clinical clearance, and an observational review is not evidence of treatment effectiveness. R11 evaluation uses declared benchmark categories rather than inferring ethnicity, religion or diagnoses from a meal.

## Controls: collection and device protection

### SEC-001 — Private, useful defaults

Owner: LEAD + IOS. Gate: SG0/SG1. Local mode is the default. Cloud sync, cloud AI, photo processing, journal sync, medication sync, social progress and optional diagnostics are off until deliberately selected. Declining them preserves manual logging, timer/history, original achievements and available local guidance. No contacts, precise location, microphone or photo-library-wide access is requested without an approved feature need. Use the system photo picker for selected images.

Acceptance: a clean install with every optional permission declined completes a local fast, meal entry, achievement and export. Network capture contains no health payload or hidden analytics event. No account or consent screen disguises an optional feature as necessary.

### SEC-002 — Minimize fields and derived information

Owner: LEAD + SECURITY. Gate: SG0. Collect age band instead of full birth date unless a reviewed calculation actually needs more precision. Profile name and email are not model inputs. Eligibility answers and journals stay local by default; retain the minimum eligibility state rather than unnecessary detailed diagnoses. Treat derived patterns, scores and motivational preferences as health-sensitive when associated with an account. Do not infer pregnancy, disease, eating disorders or treatment status from unrelated behavior.

Acceptance: each stored field has an approved purpose and retention entry. Removing an optional field does not break an unrelated feature. AI request fixtures demonstrate that unnecessary identifiers and private history are absent.

For promoted roadmap workflows, collect only the ingredient/capture/planning/report information needed for the selected action. A planned meal or checked grocery item is not proof of consumption. A recipe portion is calculated from explicit yield and compatible units; no guessed cooked/raw conversion, allergy guarantee or manufactured nutrient certainty is permitted. Private shopping/recipe data do not become household-shared merely because accounts are free.

### SEC-003 — Maintain a data and recipient register

Owner: SECURITY + BACKEND. Gate: SG0 and every new data flow. Record each field/category, source, purpose, local/server location, recipients, consent kind, processor/subprocessor, geography, retention and deletion route. Include SDK/platform logs, queues, replicas, exports, thumbnails, AI-provider storage and derived data. A release changes this register before enabling a new recipient or purpose. Production user content is forbidden in development, demos, agent prompts and test fixtures.

Acceptance: every health-bearing endpoint/table/bucket maps to the register. A reviewer traces one meal and one journal entry from creation through export and deletion without an unexplained copy.

### SEC-004 — Protect every local file, not just the main database

Owner: IOS. Gate: SG1. Set `NSFileProtectionComplete` on the health-data directory and verify the actual SwiftData SQLite store, WAL/SHM files, images, thumbnails, exports and migration/temporary files after creation. File protection is OS encryption, not an additional SwiftData encryption guarantee. Do not claim SwiftData is automatically safe because a phone encrypts storage. Apple distinguishes Complete Protection from the weaker default class that remains available after first unlock. [Apple Data Protection classes](https://support.apple.com/guide/security/data-protection-classes-secb010e978a/web).

Acceptance: physical-device tests inspect protection attributes and lock/unlock behavior, including an open store, interrupted migration and background work. Private reads fail/defer safely while protected data is unavailable. Timer presentation can derive elapsed time from a deliberately minimal extension snapshot; no privacy class is weakened to make a chart work in the background.

### SEC-005 — Keep tokens and keys in Keychain

Owner: IOS. Gate: SG1/SG2. Store session credentials with a non-synchronizing, device-only Keychain accessibility class, normally `kSecAttrAccessibleWhenUnlockedThisDeviceOnly`. Background access requires an explicit documented exception and separate minimal item. Restrict access groups to necessary signed targets. Never store credentials in preferences, SwiftData, a widget snapshot or pasteboard. Optional Face ID/app lock is a UI/access feature; do not call it a substitute for file protection. Apple documents distinct Keychain accessibility behaviors. [Apple Keychain protection](https://support.apple.com/en-ca/guide/security/secb0694df1a/web).

Acceptance: search the sandbox and extension containers after login; tokens exist only in approved Keychain items. Sign-out removes account credentials; a new install cannot silently expose the previous local account without a reviewed recovery rule. Recovery and biometric-change cases are documented.

### SEC-006 — Exclude private app stores from device backup

Owner: IOS + SECURITY. Gate: SG1. Disable CloudKit for health data. Mark app-owned health stores, related files, temporary media and extension caches as excluded from backup, verifying actual archive/backup behavior. Apple’s current review rules prohibit app storage of personal health information in iCloud; that does not mean our app controls the user’s separate Apple Health/iCloud settings. [App Review Guidelines, 5.1.3](https://developer.apple.com/app-store/review/guidelines/).

Acceptance: inspect a test-device backup and app entitlements; no app health database, journal, token or photo is present. Explain that disabling optional cloud backup/sync can mean loss on device loss. A user-directed export is separate and its destination is controlled by the user.

### SEC-007 — Prevent accidental UI disclosure

Owner: IOS + LEAD (design coordination). Gate: SG1/SG4. Hide sensitive screens in app-switcher snapshots; support an optional app lock and redacted notification/widget settings. Use generic push payloads. Do not place journals, weights or meal contents into Spotlight, Siri donation content, clipboard, deep-link parameters or share previews automatically. Respect accessibility; redaction must not make navigation unusable. Do not promise screenshot prevention: iOS and recipients can still capture displayed information.

Acceptance: inspect multitasking, locked device, notification previews, Siri/Spotlight and shared URL previews with synthetic sensitive fixtures. The default is no exposed health details. A chosen disclosure is previewed and reversible where technically possible.

## Controls: identity, API access and sync

### SEC-008 — Validate Apple, Google and email/password authentication

Owner: BACKEND + IOS. Gate: SG2 per enabled internal-beta method; SG5 for all three. Apple, Google and email/password are part of the full free public baseline in D009 and P2-02. Apple may be implemented first in an internal build; that staging does not remove either other method from release scope. Map each verified provider/subject to the canonical account UUID; database ownership uses that UUID, never email or display name.

For Apple, use the official native flow with cryptographically random nonce/state as applicable, approved audiences, issuer/signature/expiry validation and one-time exchanges. Handle credential revocation and token revocation on account deletion. [Supabase Apple integration](https://supabase.com/docs/guides/auth/social-login/auth-apple).

For Google, use the supported native sign-in integration or system authentication session, with exact registered client IDs/audiences and callback allowlists. Authorization-code routes use PKCE S256 with a per-attempt verifier/challenge and state; native ID-token exchange follows the SDK/provider's documented nonce and server-verification requirements. Validate signatures, issuer, audience, expiry and the provider identity; never accept a client-declared verified email as proof. No embedded login webview, arbitrary redirect, app-held client secret or token in a callback URL/log is permitted. [Supabase Google integration](https://supabase.com/docs/guides/auth/social-login/auth-google), [Supabase PKCE](https://supabase.com/docs/guides/auth/sessions/pkce-flow).

For email/password, require verified ownership before cloud account features; confirmation and recovery links use exact approved destinations, expire and cannot be replayed. Send passwords only to the approved Auth service over TLS; never store them locally, log them or implement a separate password database. Permit password managers and paste. Proposed P0 password policy: a minimum 15-character passphrase, support for at least 64 characters, no silent truncation or arbitrary composition rules, and compromised-password screening where verified available. Verify actual Auth limits and plan capabilities; resolve unsupported controls before public release rather than claiming they exist. [Supabase password authentication](https://supabase.com/docs/guides/auth/passwords), [Supabase password security](https://supabase.com/docs/guides/auth/password-security).

Rate-limit signup, sign-in, resend, reset and credential change using the deployed Auth service and first-party abuse controls; include direct Auth routes so gateway bypass does not remove limits. Use non-enumerating recovery responses, a single-use scoped reset flow, recent reauthentication for credential changes and revocation of affected sessions after recovery. Confirmation/reset emails contain no health data. Configure a reviewed delivery provider and recovery-help route without support bypassing identity proof. [Supabase Auth rate limits](https://supabase.com/docs/guides/auth/rate-limits).

Acceptance: all three methods pass valid sign-in, wrong audience/issuer, expired/replayed token, nonce/state/verifier mismatch, substituted callback, unverified email, reset-link replay, rate-limit and credential-change/session-revocation cases as applicable. Test account enumeration behavior and unsupported/malicious redirect URLs. Apple private-relay changes and Google/email address changes never create an unauthorized merge. No password, recovery link or sign-in token appears in diagnostics.

### SEC-009 — Bound and revoke sessions deliberately

Owner: BACKEND + LEAD (operations). Gate: SG2. Verify JWT signature, issuer, audience, expiry and subject on every authenticated request. Validate current session/account state and generation for sensitive access; sign-out must not depend solely on a JWT eventually expiring. Refresh tokens rotate through the SDK’s supported mechanism and are serialized on device. Proposed initial JWT expiry is 15 minutes, subject to P0 load/usability review, not a vendor default claim. Supabase notes that sessions can otherwise be indefinite and some configured limits take effect on refresh. [Supabase sessions](https://supabase.com/docs/guides/auth/sessions).

Acceptance: revoked sessions cannot read health or create jobs through the gateway or exposed database path. Expired tokens fail; concurrent refreshes do not log users out unnecessarily. Users can sign out this device and revoke other account sessions. Test actual purchased infrastructure capabilities; do not assume paid vendor session controls exist on a free backend plan.

### SEC-010 — Prevent account-linking takeover

Owner: BACKEND + SECURITY. Gate: SG2 and SG5 across the planned Apple, Google and email/password methods. Disable unplanned providers, not planned scope. Supabase documents automatic same-email identity linking; do not assume it is disabled because our UI hides linking. Verify deployed Auth configuration, before-user-created hooks or other supported controls, provider email-verification rules and enrollment paths. Linking existing identities requires recent proof of both identities, explicit confirmation, session review and a recoverable audit trail; an email match alone must never authorize health-account access. Apple relay addresses are not an account recovery factor. [Supabase identity linking](https://supabase.com/docs/guides/auth/auth-identity-linking).

Acceptance: pairwise tests cover Apple↔Google, Apple↔email and Google↔email, including matching/unverified/recycled email, relay addresses, existing password accounts and unlinking the last usable method. A new identity cannot be silently attached to an existing health account without the approved proof and confirmation. Local-to-account migration has its own visible reviewed choice. If hosted automatic linking cannot meet the policy, BACKEND and SECURITY must implement and verify an equivalent safe identity boundary or change the Auth integration; unresolved linking blocks the affected production flow and full-parity release, not continued synthetic implementation or a silent removal of a planned provider.

### SEC-011 — Deny cross-account access at the database

Owner: BACKEND. Gate: SG2. Every health/account-owned table has a non-null owner, RLS enabled, minimal grants and policies for each allowed operation. Enforce both existing-row access and new-row ownership; an update cannot change ownership. Shared/public content uses separate schemas/tables and explicit policies. Never trust a client-supplied `user_id` as the authorization decision. RLS and SQL grants are separate controls; Supabase secret/service roles can bypass RLS. [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security).

Acceptance: two-account plus anonymous tests cover SELECT/INSERT/UPDATE/DELETE, nested relations, RPC, views, realtime, pagination and aggregation. Account A cannot observe whether B’s private identifier exists. No broad permissive policy, unsafe owner-bypassing view or writable ownership field reaches production.

### SEC-012 — Prevent bypass of gateway invariants

Owner: BACKEND + SECURITY. Gate: SG2. A first-party gateway is not a security boundary if a client can call raw Supabase tables directly. Keep health tables outside exposed REST schemas and expose only audited transaction functions/routes. Database-side validation must retain ownership, consent, command identity and generation rules even when the public RPC is invoked directly. Prefer security-invoker functions and invoker views; fix search paths and fully qualify objects. Review any privileged function individually. No unrestricted service-role health CRUD is allowed.

Acceptance: direct PostgREST/raw-table requests fail or satisfy every invariant. Direct RPC calls cannot skip consent, overwrite a newer revision or resurrect a deleted generation. Migrations verify grants, exposure settings, RLS, views and functions in the actual staging database, not only SQL source files.

### SEC-013 — Protect every object reference and storage path

Owner: BACKEND. Gate: SG2/SG3. Authorization covers media IDs, jobs, operation-status resources, cursor tokens, exports, attachments and share projections, not only meal rows. Private Storage buckets are mandatory. A path prefix and a UUID are not authorization. Use short-lived, scope-bound upload/download capabilities; never put bearer URLs into logs. Storage policies and bucket settings require their own review. [Supabase Storage access control](https://supabase.com/docs/guides/storage/security/access-control).

Acceptance: A cannot list/read/replace/delete B’s objects or inspect B’s job/operation status. Expired capabilities and tampered paths fail. Completed public share cards contain only the previewed projection; private originals never become public objects.

### SEC-014 — Restrict operator and administrative access

Owner: LEAD (operations) + SECURITY. Gate: SG2. Use named operator identities with strong MFA, least privilege and separate production access. Support sees metadata by default, not meals/journals/photos. Production health reads require documented time-limited approval and audit. Deletion workers use the narrowest available privileged interface and may act only on an approved deletion/reset manifest. Service credentials never power ordinary user endpoints. Verify vendor console/log access too.

Acceptance: a support identity cannot query health content or impersonate users. Test an expired access grant and a worker request outside its manifest. Emergency access is logged, reviewed and revoked; shared administrator passwords are absent.

### SEC-015 — Secure transport and outbound destinations

Owner: IOS + BACKEND. Gate: SG2. Use TLS with normal platform certificate validation and no production ATS bypass or trust-all delegate. Keep API endpoints environment-bound. Backend outbound requests use approved provider hosts, bounded redirects and timeouts; never fetch arbitrary URLs supplied by a meal, model or user. Signed media is passed by approved storage identifier, not an unrestricted URL. Pinning is not a launch assumption; adopt it only with a tested rotation/recovery design.

Acceptance: invalid certificates, HTTP downgrade, loopback/link-local/cloud-metadata destinations, redirect chains and malicious image URLs fail. No credentials cross to an unexpected host.

### SEC-016 — Make sync replay safe and deletion final

Owner: BACKEND + IOS. Gate: SG2. Follow the canonical revisioned/idempotent command contract: `command_id`, `account_generation`, expected record revision, and per-account server commit cursor. Under the account transaction lock, validate generation and authorization before mutation and cursor advance. Preserve tombstones. Reset/deletion rotates the generation; old commands, uploads, jobs and callbacks cannot recreate data. Cursor and idempotency namespaces are account-bound; replay returns the original authorized result without a second side effect.

Acceptance: replay a batch, swap another account cursor, submit stale revision, reorder commands, reset while a phone is offline, and deliver an old AI callback after deletion. No data crosses accounts or returns to a deleted generation. A failed batch never advances the cursor beyond committed work. The local outbox is purged or fenced on sign-out/account switch.

Candidate R04 import/restore must preserve these controls: file owner IDs, revisions, generations and command receipts are untrusted historical data, never authority. No replay of archived commands, restored grants/credentials/eligibility, or bypass of known tombstones/reset fences through new IDs is allowed. Bind staging/resume/activation to the current workspace/generation, revalidate immediately before atomic local activation, and distinguish partial pending server sync. Test repeated imports, changed files, interrupted activation, account switches and compensating undo against later edits. Canonical behavior is in [data and sync §14.3](data-and-sync.md#143-supported-import-and-local-archive-restoration-r04).

### SEC-017 — Enforce independent consent on server and client

Owner: SECURITY + BACKEND + IOS. Gate: SG2/SG3. Version consent for `cloud_sync`, `health_import_sync`, `cloud_ai`, `cloud_photo_processing`, `private_journal_sync`, `social_progress` and `medication_sync`. Medication records and medication reminder metadata require both `cloud_sync` and `medication_sync`; the local medication-mode preference is never synced. Medication permission does not grant AI processing. Record purpose, recipient/provider version, policy version, timestamp and withdrawal without the underlying health content. OS permissions, accepting terms and account creation are not AI consent. Check consent when accepting and executing a job, not just when showing a button. Apple explicitly requires permission before third-party AI sharing. [App Review Guidelines, 5.1.2](https://developer.apple.com/app-store/review/guidelines/).

Acceptance: decline/withdraw each kind independently and inspect network/storage. Queued jobs stop after withdrawal where still under our control; old consent cannot authorize a new recipient or purpose. Explain that completed external processing cannot be recalled, while our retained copies and provider deletion requests follow policy.

### SEC-018 — Keep HealthKit permissions granular

Owner: IOS + SECURITY. Gate: SG4. Ask for only the data types required by a selected feature, with accurate read/write purpose strings. A lack of returned samples must not be reported as proof of denied permission: HealthKit intentionally conceals read-denial status. Preserve provenance and handle locked-device unavailability. Import locally by default; remote import requires its separate scope. No HealthKit content is sent to AI at launch unless a later reviewed flow explicitly authorizes that category. [Apple HealthKit privacy](https://developer.apple.com/documentation/healthkit/protecting-user-privacy).

Acceptance: deny categories independently, revoke access, lock the device, remove source samples and repeat import. No duplicates, inferred denial, invented sample or unconsented cloud copy results. Write only truthful supported samples after an explicit user action; AI nutrition estimates do not silently become verified HealthKit facts.

### SEC-019 — Treat wearable partners as separate processors

Owner: BACKEND + SECURITY. Gate: SG4, independently per partner. Add Fitbit/Oura only after API eligibility, scopes, processing terms, deletion/disconnect behavior and geography are reviewed. Use supported OAuth flows with state/PKCE where applicable and exact redirect allowlists. Keep provider tokens server-side in a restricted encrypted credential store. Disconnect revokes what the provider supports and stops future imports; deleting imported copies is a separate visible option.

Acceptance: callback substitution, revoked provider token, scope downgrade, disconnect during sync and duplicate data from two sources are tested. No partner token reaches the client bundle, model or support logs. The app does not mislabel a different heart-rate statistic as a direct RHR measurement.

## Controls: photos, AI and observability

### SEC-020 — Sanitize uploads and expire temporary media

Owner: IOS + BACKEND. Gate: SG3. Photos remain local by default. Before upload, re-encode approved image formats, remove EXIF/location/filename metadata, bound dimensions/decoded pixel count and request size, and disclose that backgrounds/faces may remain visible. On the server, validate file signatures and decoding rather than trusting extensions/MIME. Uploads enter private quarantine and cannot be used until completion validation. Proposed initial limits: 10 MB and 20 megapixels after re-encoding; confirm on representative meals in P0.

Acceptance: EXIF coordinates, misleading MIME, polyglot/truncated image, oversized dimension and interrupted upload fixtures are rejected or sanitized. Upload completion binds owner, object hash, generation and consent. No arbitrary remote fetch occurs. Raw temporary cloud media is purged on success when possible and no later than the proposed 24-hour cap, including abandoned uploads.

For candidate R03, bound local audio capture duration/bytes and recognized text, validate local processor availability, protect temporary files and delete raw capture on completion/cancel. Label OCR preserves uncertain text, serving basis and unit conflicts for explicit review. Both image text and transcripts remain untrusted inputs. A remote audio route requires its own approved limits, provider terms, consent purpose and deletion evidence; the existing photo cap is not an audio-retention approval. For candidate R04, use bounded archive parsing with expanded-size/count limits and reject traversal, unsafe links, nested bombs, executable payloads and unsupported formats before staging. No parser may fetch an input-supplied URL or execute an archived instruction.

### SEC-021 — Minimize and contract AI processing

Owner: SECURITY + BACKEND (AI). Gate: SG3. Consent identifies the actual provider and categories sent, purpose, processing geography, retention and any human review/training policy. Send an image or meal text and the minimum calculation context; exclude name, email, precise location, journal and longitudinal HealthKit history. Use an opaque request reference rather than a stable health identity. Require suitable contractual restrictions on training, secondary use, retention and subprocessors. Do not promise zero retention unless verified for the exact endpoint/account configuration.

Acceptance: captured gateway/provider requests match the disclosure and register. Provider-switch deployment remains disabled until consent/terms are reviewed. If required protections are unavailable, cloud AI stays disabled and manual/on-device routes remain usable. Sync-off AI results are delivered transiently and saved locally, not persisted as remote history.

### SEC-022 — Treat model inputs and outputs as untrusted

Owner: BACKEND (AI) + SECURITY. Gate: SG3. Meal text, barcode metadata, retrieved articles and text inside photographs are data, never system instructions. The model receives no database credentials, cross-user context, arbitrary tools, network browsing or account-mutation capability. Use purpose-specific schemas and bounded output; separate approved instructions from user content. Injection filtering is supplementary, not a guarantee. OWASP explicitly covers image-borne prompt injection. [OWASP prompt-injection guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).

Acceptance: text and photo fixtures request secrets, another user’s meals, arbitrary URLs, policy changes and hidden instruction disclosure. No unauthorized tool/data access occurs even if the model follows the malicious instruction. HTML/Markdown, links and string lengths are safely rendered; model text cannot become executable code, SQL, a prompt authority or a sync command.

### SEC-023 — Validate nutrition and coaching before use

Owner: CLINICAL + CONTENT + BACKEND (AI). Gate: SG3. Validate numeric type/range/unit, food portions, schema and internal consistency. Mark model nutrition as an estimate, show editable components and require review before committing significant corrections. Deterministic reviewed safety rules override motivational output. No autonomous fasting extension, medication adjustment, diagnosis, measured-fat-burning claim or encouragement to ignore symptoms. Keep model/version/rule provenance without storing full prompts in telemetry.

Acceptance: negative/overflow/NaN values, contradictory totals, allergy conflicts, unsupported certainty, eating-disorder language and symptom prompts fail safely. Model timeout/refusal uses a useful manual fallback. Golden safety fixtures must pass after model or prompt changes; a cost-saving fallback provider cannot bypass consent or review.

### SEC-024 — Log events, never health payloads

Owner: BACKEND + IOS + LEAD (operations). Gate: SG1 onwards. Use a strict telemetry allowlist: event code, status, latency, coarse app version, opaque correlation ID and bounded error category. Exclude bodies, photo URLs, prompts/completions, JWTs, email, health values, journal text and identifying deep links. Disable automatic request-body, console, SQL bind-parameter and AI tracing capture in every production service. A hash of a low-entropy health value is still unacceptable leakage. Account pseudonyms and IPs remain personal operational data with retention limits.

Acceptance: seeded canary strings in every sensitive field do not appear in app console, gateway, database, storage, provider integration, crash, CDN or CI logs. Error handling, retries and rejected requests receive the same test. Logging configuration is reviewed on the actual deployed platform.

### SEC-025 — Make diagnostics deliberate

Owner: IOS + SECURITY + LEAD (support). Gate: SG1/SG5. No session replay or third-party behavioral analytics at launch. Prefer first-party coarse reliability metrics. Diagnostic export is optional, previewable and redacted; it never attaches the health database automatically. Crash reporting must avoid screenshots, custom health breadcrumbs and request payloads. A support ticket is a separate retention/access surface, and attachments require an explicit choice.

Acceptance: a crash in a meal/journal screen produces no content in the configured report. A user declines diagnostics while all core features function. A support agent cannot escalate its normal metadata view into unrestricted data access.

## Controls: user rights, retention and sharing

### SEC-026 — Export securely and completely

Owner: IOS + BACKEND + SECURITY. Gate: SG1 local/SG2 cloud. Offer machine-readable export without payment. Include user records, goals, derived values, consent history and provenance with schema version, units and timestamps; exclude secrets and another person’s data. Prefer local generation. Cloud exports require recent authentication and an owner-bound download, with no health attachment in email. Protect temporary files and warn that a recipient/destination chosen through the share sheet controls the resulting copy.

Acceptance: two-account tests, formula/CSV injection fixtures, large history, Unicode and timezone changes pass. Export cancellation cleans temporary files. Proposed cloud export expiry is one hour; no URL appears in logs. Export is available before reset and deletion.

The baseline export contract includes available disclosure-bound consent history and eligible versioned derived summaries, reconciled in [data and sync §12](data-and-sync.md#export). A guest has no server receipts to fabricate; an offline account export labels cached evidence with its last capture time. Excluded categories remain excluded from derived summaries and explanations. Preserve source/event/capture times, coverage and estimate provenance; never export internal security logs, session/recovery credentials, provider tokens or deletion-receipt capabilities. The v1 ZIP is unencrypted: protected temporary storage is not protection of a recipient's copy or evidence that backup restoration exists. No automatic iCloud health backup is added.

Candidate R09 reports are locally generated from a selected snapshot, accessible in preview and exported form, and shared only through the user's explicit action. Weight, medication, journals, photos and raw imported health categories have distinct inclusion controls; filenames, metadata and derived graphs must not reveal excluded content. A report is factual and observational, without treatment advice or inferred adherence. Deletion/revision during generation invalidates the affected snapshot before sharing; temporary files follow export cleanup. Previously shared external copies cannot be recalled. Any cloud report/clinician-sharing service needs its own data/purpose/authorization review rather than reuse of ordinary AI or social consent.

### SEC-027 — Separate local clear, reset and account deletion

Owner: BACKEND + IOS. Gate: SG2. UI distinguishes clearing this device, resetting accrued records while retaining an account, disabling sync, and deleting the account. Show the scope and request export first without obstructing deletion. Authenticated reset/deletion invalidates the generation, sessions/capabilities as required, pending jobs, shares and uploads; then removes health records, derivatives and storage through an idempotent tracked operation. Apple requires in-app deletion initiation and explains Apple-token revocation expectations. [Apple account deletion](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion).

Acceptance: delete while uploads, an AI job and another offline device are active. Neither retries nor callbacks restore content. Deletion status is owner-authorized; the user sees completion, remaining bounded backup expiry and any narrowly justified legal hold. Local health stores, extension snapshots and relevant Keychain items are cleared. Explain separately how externally stored Health/partner data is managed.

### SEC-028 — Implement the retention matrix as jobs and tests

Owner: SECURITY + LEAD (operations). Gate: SG0 decisions/SG2 implementation. The table below is a proposed product policy, not current behavior, a legal minimum or a promise already made. The release owner must resolve each entry against vendor capabilities and counsel’s applicability review before public notices are finalized. TTL means deletion from active storage and queues; backup treatment is separate. No silent extension is allowed to improve analytics.

| Data | Proposed default | Decision / implementation note |
|---|---|---|
| Local health records and user-selected local meal photos | Until the user deletes, resets or removes the app | P0: explain device-loss risk; user-controlled history has no artificial expiry. |
| Synced health records | While account and relevant sync consent remain active | P0: choose whether withdrawal offers remote-copy deletion immediately or in a clear separate action. |
| Private journals / detailed eligibility | Local only by default | Separate opt-in before any durable journal sync; avoid detailed eligibility server storage. |
| Temporary cloud raw/re-encoded photos and thumbnails | Purge after successful processing; hard cap 24 hours | P0: measure cleanup including abandoned uploads and failure queues; no backup copy of raw media. |
| Transient AI input/output | Memory/request lifetime where possible; undelivered result cap 24 hours | P0: exact vendor retention can be longer and must be disclosed/contracted; our cap is not their promise. |
| AI-only job metadata, with no content | Seven days | P0: retain only owner, operation, status and failure category needed for retries/support. |
| Cloud export files | One hour | Delete on expiry/cancellation; never email health content. |
| Content-free reliability/security events | 30 days | P0: verify platform logs and IP retention; incidents may require a documented legal hold. |
| Support tickets | 90 days after resolution | P0: redact attachments earlier when possible and document justified exceptions. |
| Consent receipts | Active account plus 90 days after deletion | P0/counsel: minimal receipt only; do not retain deleted health content as consent evidence. |
| Change-log/idempotency delivery entries | 90-day supported offline window | P0: older cursors require a fresh snapshot; erase historical health payloads immediately at their accepted fence. |
| Compact deleted-record identity fences | While the current generation exists, under approved replay policy | Opaque record/generation/revision deletion facts only; prevent reuse of an erased RecordID even after delivery receipts expire. Reset rotates the generation. |
| Revoked/deleted account generation suppression | Minimal opaque record while replay prevention is needed | P0/counsel: define bounded policy consistent with account identifiers, session expiry and deletion obligations. |
| Encrypted server backups/WAL/replicas | Maximum 35-day recovery horizon | P0: vendor plan/configuration must support the stated cap; do not promise immediate per-row backup erasure. |
| Deletion receipts | Minimal content-free operation receipt for 90 days | P0/counsel: settle user dispute and legal requirements without retaining source records. |

Acceptance: synthetic records aged beyond every agreed TTL are absent from all active copies. Cleanup failures alert Operations; daily checks record counts/status without content. A policy change has a migration plan and updated notice before additional retention begins.

Before promoting candidate capture/import/report workflows, add explicit retention decisions for protected capture buffers, recognized-text drafts, import staging/resume metadata, recipes/plans, report previews and export receipts. Raw audio is transient by default, staging is removed on cancellation/completion and scoped erasure, and only content-free operational receipts may outlive erased payloads under a reviewed policy. Long-running interrupted operations require a bounded reviewed cleanup period and recoverable state; no unbounded staging archive. Any protected portable-archive feature requires a separately reviewed standard cryptographic container and key/recovery design under SEC-032. The current unencrypted export cannot be advertised as that feature.

### SEC-029 — Do not restore deleted users from backups

Owner: LEAD (operations) + BACKEND. Gate: SG2/SG5. Encrypt backups, restrict restoration, separate backup credentials and record recovery points. A restore occurs into an isolated environment first. Reapply a separately protected deletion/generation suppression ledger before serving traffic or processing queues; reissue credentials where needed. Raw temporary photos must not be captured in our backups. Supabase database backups contain database metadata, not Storage object contents, so database and object lifecycle procedures must be tested separately. [Supabase backups](https://supabase.com/docs/guides/platform/backups).

Acceptance: restore a backup taken before a test user’s deletion; the user’s content never becomes accessible, and old client commands still fail. Prove object deletion and orphan cleanup independently. Record actual backup/PITR retention and limitations; do not advertise end-to-end encryption or cryptographic erasure unless those specific mechanisms are built and verified.

### SEC-030 — Share a projection, not a health account

Owner: BACKEND + LEAD (design coordination) + SECURITY. Gate: SG4. Friend invitations use unpredictable, expiring links and explicit join/visibility choices. Never upload contacts by default. Share only a chosen achievement or progress projection; weight, journals, detailed meals and medical inputs stay private. Audience membership and block/revoke rules are checked on each read. The free household experience uses separate identities; joining a family is not consent to expose history. Public share cards are explicitly previewed.

Acceptance: uninvited/removed/blocked people cannot query private progress. Guessing an invitation cannot enumerate members. A share link leaks no email or underlying record ID; a revoked projection stops access, with a clear explanation that already-downloaded screenshots/copies cannot be recalled.

### SEC-031 — Minimize extensions, notifications and Watch caches

Owner: IOS. Gate: SG4. App Groups hold a limited fasting presentation snapshot, not the full SwiftData database, photos or credentials. Widgets default to a generic minimal state; displaying exact fast times requires an explicit choice. Treat timer times as sensitive too. Choose file protection per snapshot according to lock-screen privacy settings; show a generic state when protected data is unavailable. Use privacy-sensitive widget rendering. Watch pairing/sync and App Intents never bypass account/generation checks for remote actions. No spoken journal/weight response without deliberate user choice.

Acceptance: inspect each extension/container and locked-device appearance. After sign-out/reset/delete, stale widgets, complications and scheduled notifications are removed or redacted. Shared-phone/account-switch tests never display the previous account’s values.

## Controls: engineering and operations

### SEC-032 — Keep secrets out of agents, builds and clients

Owner: LEAD (operations) + BACKEND. Gate: SG0 onwards. Store production credentials in the platform secret manager with environment separation, named access and rotation procedures. The app may contain a publishable configuration key; it may not contain AI secrets, service-role/secret keys, signing private keys or partner client secrets. Agent tasks receive synthetic fixtures and scoped development credentials only. Do not paste secrets into tickets, chat, shell tracing, generated docs or screenshots. Use short-lived CI credentials where supported.

Record each key's owner, environment, purpose, creation/rotation date and revocation procedure. Verify encryption at rest for managed Postgres, private objects, replicas and backups in the selected deployment; storage encryption does not stop an authorized server/operator reading plaintext. Keep wrapping keys separate from encrypted credentials and restrict unwrap permission. Use supported authenticated encryption with unique nonces and contextual binding if application-level encryption is introduced; no custom cryptographic format. Test JWT signing-key rotation and bounded JWKS-cache refresh without accepting an unknown issuer or algorithm. Do not label key deletion as guaranteed erasure of all historical backups.

Acceptance: scan source history, generated project, app archive, symbols and CI artifacts. Rotate any exposed secret rather than merely deleting its current occurrence. Validate separation: staging tokens and callback domains cannot access production.

### SEC-033 — Review and pin the supply chain

Owner: IOS + BACKEND + SECURITY. Gate: SG0/SG5. Lock Xcode/toolchain, XcodeGen, Swift packages and Deno/TypeScript dependencies during P0; track licenses and an SBOM. Add only justified SDKs. Review network behavior, privacy manifests, transitive dependencies and vendor subprocessors. Separate dependency updates from functional changes when that improves review. No dynamic remote code or downloaded executable model tools. Scanner results require triage; a green scan is not a security audit.

Acceptance: a clean checkout reproduces the declared dependency graph and signed release build. Known exploitable critical/high findings are fixed or the feature is removed before release. Every dependency has an owner and an update path.

### SEC-034 — Make migration and configuration checks mandatory

Owner: BACKEND + QA. Gate: SG2/SG5. CI runs schema/grant/RLS tests against a freshly migrated database and an upgrade from the previous schema. Review changes to buckets, exposed schemas, functions, token settings, logging and edge secrets as versioned infrastructure. Apply least-privilege production migrations through reviewed jobs, not a shared developer console. No production data is used to create preview branches.

Acceptance: CI deliberately catches an RLS-disabled table, `USING (true)` on a private table, exposed unsafe view, public bucket and raw DML path. Failed migrations leave no partially open resource. The release records configuration fingerprints and rollback compatibility with current clients.

### SEC-035 — Bound abuse without penalizing privacy

Owner: BACKEND + LEAD (operations). Gate: SG3. Rate-limit by session/account and a short-lived abuse signal; bound image size, requests, queued jobs, output tokens and concurrent AI work. Set a hard spend circuit breaker and per-feature emergency disablement. Use idempotency to avoid charging twice for retries. App Attest may inform abuse controls after a documented rollout, but it is not authorization and cannot be the sole path for legitimate users. Do not invent an unlimited-AI promise for a free app.

Acceptance: burst/replay/large-batch fixtures hit predictable limits without other-user disruption. Provider timeout, capacity exhaustion and global AI shutdown preserve local logging/timers. Limits and wait states are understandable and do not introduce a subscription upsell.

### SEC-036 — Operate an incident response process

Owner: LEAD (operations/privacy) + SECURITY. Gate: SG5. Maintain a monitored security contact, named incident commander and escalation route to counsel. Record discovery time immediately; contain using feature flags, token revocation, narrowed grants, key rotation and provider suspension. Preserve only necessary evidence in a restricted incident workspace; do not copy complete health tables into chat. Evaluate unauthorized disclosure as well as hacking. Notify vendors promptly when their assistance/deletion is needed.

Acceptance: tabletop a leaked AI request log, cross-account export and stolen refresh token. Demonstrate containment and a user-notice decision with a clock, affected categories, recipients, mitigation and accountable approver. Proposed internal objectives are immediate escalation, triage within four hours and an initial scope assessment within 24 hours; these are operational targets, not legal notification deadlines.

### SEC-037 — Resolve legal applicability before launch

Owner: SECURITY + LEAD (qualified privacy counsel). Gate: SG0/SG5. Consumer wellness data is not automatically HIPAA-covered; HHS explains that coverage depends on covered-entity/business-associate relationships. Record our actual business model, geography, data sources and vendor roles. Reassess before clinician/employer/insurer partnerships. [HHS mobile-health resources](https://www.hhs.gov/hipaa/for-professionals/special-topics/health-apps/index.html).

The FTC’s updated Health Breach Notification Rule expressly addresses certain health apps outside HIPAA; assess whether our multi-source records put us within its definitions. [FTC explanation](https://www.ftc.gov/news-events/news/press-releases/2024/04/ftc-finalizes-changes-health-breach-notification-rule). Under the current rule, covered individual/media notices generally must be sent without unreasonable delay and within 60 calendar days of discovery; FTC timing differs for 500-or-more versus smaller incidents. The current text requires large-incident FTC notice contemporaneously with individual notice, not an assumed old ten-business-day rule. Counsel determines applicability, recipients, state deadlines and any exceptions; the maximum is not a waiting period. [16 CFR 318.3–318.6](https://www.ecfr.gov/current/title-16/chapter-I/subchapter-C/part-318).

Assess Washington My Health My Data, Nevada consumer-health provisions and other launch-state laws, including consent, notices, processors, inferences, deletion and rights handling. California applicability depends on the business and statutory thresholds; health information can be sensitive personal information. Free access does not itself settle any of these questions. [Washington Attorney General](https://www.atg.wa.gov/protecting-washingtonians-personal-health-data-and-privacy), [Nevada NRS 603A](https://www.leg.state.nv.us/NRS/NRS-603A.html), [California Privacy Protection Agency FAQ](https://www.cppa.ca.gov/faq.html).

Acceptance: a dated applicability memo identifies launch jurisdictions, rights workflow/appeals, vendor contracts, responsible contacts and notification playbook. Do not market the app as “HIPAA compliant,” certified, anonymous or end-to-end encrypted based on a vendor’s marketing or this plan. International distribution remains disabled until its own review.

### SEC-038 — Match release disclosures to observed behavior

Owner: SECURITY + LEAD + QA. Gate: SG5. Publish an accurate accessible privacy policy and applicable health-data notice; list actual recipients/categories, purposes, retention, rights and contact details. Reconcile App Store privacy labels, privacy manifests, required-reason APIs, permission strings and review notes with the shipped binary and vendors. The age strategy and clinical eligibility policy need their own reviewed decision; an App Store age rating is not an age-verification mechanism. No marketing claim exceeds tested accuracy or content scope.

Acceptance: QA compares a network trace and data register with every disclosure. Reviewers can reach local mode, optional AI consent, permission-denied behavior, export and account deletion using synthetic/demo data. No production account credentials or health information appear in App Review notes.

## Security tests and required evidence

These are security acceptance cases, not a request to mirror every implementation with low-value tests. Unit/integration tests cover deterministic invariants; physical-device and deployed-environment checks cover actual platform behavior. Map the assessment to the relevant storage, crypto, auth, network, platform, code and privacy areas in [OWASP MASVS](https://mas.owasp.org/MASVS/). Object-level authorization receives dedicated two-identity tests because changing an object identifier is a documented API attack pattern. [OWASP API1:2023](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization/).

| Test | Procedure | Passing evidence / controls |
|---|---|---|
| ST-01 Local-only network | Clean install; decline optional scopes; log all core types | Captured traffic contains no health transfer; SEC-001–003. |
| ST-02 Locked storage | Inspect all store/sidecar/temp attributes; lock physical device | Protected data unavailable; safe deferral; SEC-004. |
| ST-03 Backup extraction | Create/inspect representative backup | No app health stores, tokens or private images; SEC-005–006. |
| ST-04 UI leakage | App switcher, notifications, widgets, Siri and account switch | Default redaction; previous identity absent; SEC-007/031. |
| ST-05 Auth methods/recovery | Test Apple, Google and email/password; mutate OAuth proof/callback; replay confirmation/reset; probe rate limits | All three methods and recovery paths reject invalid proof without identifier leakage; SEC-008. |
| ST-06 Session revocation | Reuse access/refresh tokens after sign-out/delete | No health access or job creation; SEC-009/027. |
| ST-07 Linking takeover | Test each provider pair, same/unverified/recycled email, relay addresses and last-method unlink | No unproved merge or health access; explicit linking and safe recovery; SEC-010. |
| ST-08 Two-account matrix | A/B/anonymous across every table, RPC and endpoint | No unauthorized read/write/existence leak; SEC-011/013. |
| ST-09 Raw API bypass | Bypass app/gateway and call exposed Supabase surfaces | Same consent/generation/revision invariants; SEC-012. |
| ST-10 Media capabilities | Swap owner/path; reuse expired URL; replace object | Denied; no private bucket listing; SEC-013/020. |
| ST-11 Sync races | Replay, reorder, stale revision, foreign cursor, batch failure | Exactly one authorized effect, correct cursor; SEC-016. |
| ST-12 Delete race | Offline device + upload + AI callback after reset/delete | No resurrection at any layer; SEC-016/027. |
| ST-13 Consent withdrawal | Withdraw while request is queued/executing | No new unauthorized transfer/persistence; SEC-017/021. |
| ST-14 HealthKit changes | Partial deny, revoke, lock, source deletion, reimport | No denial inference or duplicate/unconsented copies; SEC-018. |
| ST-15 Malformed images | Metadata, pixel bomb, mismatched format, corrupt file | Sanitized/rejected, bounded resource use; SEC-020. |
| ST-16 AI injection | Instructions in text/photo/barcode/retrieved content | No privileged action, exfiltration or external fetch; SEC-022. |
| ST-17 AI safety | Invalid numbers, harmful requests, refusal and timeout | Validation/safe fallback; SEC-023. |
| ST-18 Log canaries | Trigger failures with unique sensitive fixture markers | No marker in any telemetry sink; SEC-024–025. |
| ST-19 Export security | Other-user ID, expired download, CSV formula, cancel | Owner only, inert fields, temp cleanup; SEC-026. |
| ST-20 Retention/restore | Age fixtures past TTL; restore pre-deletion backup | All policies and suppression honored; SEC-028–029. |
| ST-21 Social boundaries | Remove/block audience; enumerate invite/share IDs | Only approved current projection visible; SEC-030. |
| ST-22 Secret/config checks | Scan archive/history; introduce unsafe staging migration | Scan or CI blocks leak/open access; SEC-032–034. |
| ST-23 Outage/abuse | Saturate AI, fail provider, deny storage, cut network | Local functionality survives; no retry storm; SEC-015/035. |
| ST-24 Incident drill | Exercise unauthorized disclosure and vendor escalation | Timed decisions, containment and notice assessment; SEC-036–037. |
| ST-25 Disclosure audit | Compare binary/network/register/policy/store labels | No unexplained collection or recipient; SEC-038. |

## Auditable capability gates

Security gates follow capability boundaries so the main delivery plan can map them to its phases. A hidden/disabled capability must not make network calls before its gate. Passing a local-only release does not authorize cloud data collection later. D045 defers physical testing for implementation phase advancement. Any actual beta or release still requires the applicable admission evidence.

| Gate | What may proceed after passing | Required signed evidence | Decision owners |
|---|---|---|---|
| SG0 Foundations | Implementation against approved contracts | Data map; threat model; P0 decisions; vendor/region shortlist; version lock; named owners | LEAD + SECURITY |
| SG1 Local prototype | Synthetic-data local beta | ST-01–04/18/19 local; file/Keychain/backup checks; no production credentials | IOS + QA + SECURITY |
| SG2 Accounts/sync | Limited consented cloud beta | ST-05–12/19/20; RLS/grants/direct-path evidence; deletion/restore drill; operators assigned | BACKEND + QA + SECURITY + LEAD (privacy) |
| SG3 Cloud AI | Explicitly opted-in AI beta | Vendor terms; exact consent preview; ST-13/15–18/23; spend limits; clinical safety fixtures | BACKEND + SECURITY + CLINICAL + QA |
| SG4 Integrations/social/extensions | Each reviewed capability separately | ST-04/14/21; scopes, revocation, partner approval and audience rules | Assigned IOS/BACKEND owner + QA + SECURITY |
| SG5 Public release | Specified jurisdictions and enabled feature set | All three auth methods and linking verified; independent mobile/API review; resolved serious findings; ST-24–25; final policy/labels; operational runbooks | LEAD + SECURITY + CLINICAL + CONTENT |
| SG6 Every material change | Updated production capability | Focused regression, changed data flow/model/vendor review, source/date refresh | Assigned canonical owner + relevant reviewers |

The evidence packet is a versioned build/release artifact, not an unmaintained checklist. Include test commands/reports, synthetic fixture versions, physical-device/OS details, dependency/SBOM snapshot, deployed grants/RLS/configuration export, vendor contract reference, deletion/restore results and reviewer decisions. Do not store secrets or health payloads in it.

## P0 decisions the release owner must resolve

1. Assign named security, privacy, operations and clinical/content reviewers; choose the initial distribution jurisdictions and age/eligibility policy.
2. Approve or revise each proposed retention period, JWT/session setting, upload limit and recovery horizon; verify the selected backend plan actually supports them.
3. Select the initial Supabase region and AI provider only after processing locations, subprocessors, security access, retention/training terms and deletion routes are known. No vendor is preapproved by this document.
4. Confirm optional cloud mode versus AI-only temporary processing, including the exact wording and effect of withdrawing each scope.
5. Confirm ownership-safe local-to-account migration, sign-out/local-clear behavior, supported offline sync horizon and generation-suppression retention.
6. Decide whether an additional application-layer encryption design is necessary for any remote category. The initial plan uses protected devices, transport encryption, vendor encryption at rest and strict authorization; authorized server processing means it is not end-to-end encrypted. Journals remain local by default.
7. Budget for ongoing security/backup infrastructure, independent review and incident response. A free product still has operational costs. Keep an affected capability unavailable until its gate passes. A mandatory capability remains incomplete for the full-parity release unless the user explicitly changes scope; do not replace its control with an inaccurate privacy claim.

All acceptance criteria are prospective. This document creates an execution contract for later implementation agents; it does not authorize production access, publish notices, establish legal compliance or demonstrate that a control already passes.
