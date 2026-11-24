# Task Brief — P0-04 policy and content preparation

## Identity

- Task ID: P0-04-policy-preparation.
- Work package ID: P0-04.
- Requirement IDs: none verified by this preparation package. Future consumers include `safety.eligibility`, `safety.stop_support`, `safety.independent_claims`, the protein/zone/medication requirements and education requirements.
- Owner and role: `/root/policy_preparation`, engineering preparation for CLINICAL and CONTENT.
- Independent reviewer: LEAD and a second engineering reviewer for preparation completeness; qualified clinical/content approval remains separate.
- Baseline: the hashes in `evidence/P0-execution/baseline.json`; no Git repository exists.

## Outcome

Prepare reviewable policy dossiers, an unavailable-state resource and an original editorial inventory. An engineer can continue synthetic development without mistaking an unsigned document for clinical clearance or a draft outline for published learning.

## Read first

D002–D005, D013–D015, D018, D023–D028; O002/O003/O004/O009/O015; implementation-plan P0/P3/P4/P5/P8; product-and-design §§4, 7 U04/U08/U11; architecture §§5–6, 8.5; data-and-sync §§4, 6, 12; security-and-privacy medication boundary/SEC-003/SEC-021–023/SEC-028; quality-and-testing Q-SAFE, Q-PROT, Q-EST, Q-MED, Q-CONTENT and claim review.

The only version frozen here is preparation format `1`. No clinical rule, formula, content version or runtime API is approved. No implementation prerequisites apply to P0-04.

## Owned scope

- Owned paths: `Resources/`; this brief; the corresponding handoff and `evidence/P0-04-policy-preparation/`.
- Shared paths: root owns decisions, backlog, status and canonical specifications. Findings go to root.
- Input: canonical specifications and named unresolved decisions. Output: JSON preparation resources, dossiers, inventory, structural tests and review evidence.
- Unavailable behavior: no approved policy/model/clinical copy; future consumers must return an explicit unavailable result and preserve manual non-fasting tools and the ability to end an existing fast.
- Exclusions: no live policy, physiological formula, clinical signoff, real-user study, remote processing, media publication, native UI or phase advancement.

## Acceptance and verification

| Obligation | Expected result | Evidence |
| --- | --- | --- |
| P0-04 candidate policies | O002/O003/O004/O015 each name inputs, review questions, required qualified evidence, missing artifacts and downstream gates | Review dossiers and structural unit tests |
| P0-04 original content plan | Original proposed article/audio/video inventory has owners, accessibility deliverables, rights/review/revision/withdrawal workflow | Content inventory, checklist and structural tests |
| No fabricated approval | Approval, numeric rules, models, reviewer identities and signed evidence remain absent | Safe unavailable resource; all dossiers; test output |
| Independent review | LEAD/CONTENT review preparation completeness only | Root records actual reviewer evidence |

## Data and security impact

Resources contain no health records or personal information. Future safety answers remain local sensitive records; medication is excluded from general AI/social/surface routes. No file grants consent or permits remote transfer. No database, API or local store migration occurs. Future runtime loaders must validate signed version/hash/scope/revocation and fail closed; this package does not implement those loaders.

## Open items and integration

Qualified reviewers and signed, versioned artifacts are absent. O002/O003/O004/O015 block affected live behavior and O009 blocks educational publication. Their absence does not prevent preparation acceptance. Root must obtain independent preparation review before marking P0-04 verified. P0-05/P0-06 still prevent P0 phase completion. The next eligible action is preparation review and later policy production by the designated qualified people; there is no approval to skip phases.
