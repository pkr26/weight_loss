# Task Brief

## Identity

- Task: P0-06-navigation-alignment; parent P0-06
- Owner: root / LEAD + DESIGN
- Reviewer: contracts_review / IOS; coverage_qa_review / QA
- Baseline: November 14 unversioned planning workspace; no native app or Git repository
- Requirements: all baseline routes; medication.mode; food entry, progress, learning and challenge navigation; enh.accessibility

## Outcome and scope

Apply the user's explicit choice to match Zero's features and closely follow its navigation. Supersede the earlier Today/Food/Progress/Guide hierarchy. Review public primary navigation evidence, then update AGENTS, README, accepted decisions, product routes, architecture/module ownership, backlog acceptance, research synthesis and QA obligations consistently.

Root owns all changed repository paths. Research and review agents are read-only. Existing source reports/handoffs remain historical evidence with a supersession note where needed. No HTML concept redesign, native implementation, production action, purchase or external messaging is included.

## Acceptance and verification

Current navigation instructions agree across canonical files, food is not assumed to require a separate tab, Explore discovery and Me history/achievements have explicit routes, and optional Meds behavior preserves local privacy and unsaved work. Source facts are distinguished from uncertain current tab ordering and independently specified draft/deep-link behavior.

Run `python3 scripts/validate_plan.py`, inspect stale navigation references and obtain independent document review. Record actual evidence under evidence/P0-06-navigation-alignment/. This completes a documentation subtask; P0-06 native prototype, user research and accessibility acceptance remain unverified.

## Data and integration impact

No record schema, consent, clinical gate or domain command changes. The existing local-only medication mode controls the optional destination. Original branding/assets and free access remain required. No migration runs because no app exists. Update one module/routing contract and its consumers together; the next work is P0-06 native interaction validation, alongside eligible P0-02/P0-05 contracts and toolchain work.
