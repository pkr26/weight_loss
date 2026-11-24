# Task Brief

## Identity and outcome

- Task/package: P0-05-swift-mutation-repair / P0-05.
- Owner: /root; diagnostic engineer: contract_baseline; independent acceptance
  audit: security_review. No clinical qualification is implied.
- Baseline: existing `evidence/P0-execution/execution-report.json`, unchanged
  Foundation model `e431f3dacf736ae360690cdfb7bcf567da70be3b137a2f5fd0816415921375ca`.
- Requirement IDs: P0 prerequisite verification only; no native product acceptance.

Determine whether the unqualified custom Swift mutation run can be repaired
without a native SDK. Prove a known fault is actually compiled and exercised
before rerunning its complete declared mutation scope. Never infer success from
a raw tool score or reinterpret a baseline/infrastructure failure as a kill.

## Scope and contracts

Read README, status, decisions D022/D033, P0 plan/backlog/workflow, architecture
boundaries, quality mutation rules and the prior qualification packet. Root owns
this brief/handoff and `evidence/P0-05-swift-mutation-repair/`; the diagnostic
engineer writes only `adapter-audit.json` and fresh copied-package probes outside
the repository. Original prototype, tests, pinned upstream source and production
contracts are read-only. Any needed change requires a separately claimed path.

Root subsequently approved two isolated external Muter17 source repairs after
retained diagnostic probes: preserve discovered AST identity across rewriting,
then capture original-node mappings before rewriting children. Each uses a fresh
copy, preserves the upstream checkout/dependency lock/operators, and records its
exact patch/build hashes and independent review in this packet. The diagnostic
engineer owns their bounded evidence/receipt files here; no app source edit is
authorized by these repairs. The final host campaign expands from the historical
57-point router checkpoint to all five current compiled model/persistence files
in `evidence/P0-06-study-choice-restoration/source-hashes.json` and the unchanged
frozen CLI harness. Its adapter/inventory/materialization/sentinel/strict reports
must be independently reviewed before accepting any component score.

Inputs: verified pinned tool binaries/source, copied synthetic package, original
source/test hashes, complete operator list and failing known-fault evidence.
Outputs: exact command/artifact/environment/activation observations; qualified
complete results if possible, otherwise a precise failed criterion.

## Verification and limitations

Require unchanged passing unmodified baseline, matching changed operator bytes,
demonstrated fault activation, then all declared mutants and strict >95%. Retain
every survivor and invalid/timeout/infrastructure result. No source/operator
exclusion or suppression is allowed to inflate a result. A one-mutant probe is
diagnostic only. Independent review must match the scope actually tested.

Recheck actual full-Xcode locations and remaining P0 acceptance separately.
P0-05/P0-06 stay blocked unless their complete criteria pass. No P1–P8 advance,
production action, service purchase, global toolchain change, real data or schema
migration is part of this subtask.
