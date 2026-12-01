# P0-05 required mutation source inventory handoff

P0 requires 17 distinct source paths. The inventory covers eight Python
tools, five Swift host sources, three native Swift wrapper and UI sources,
and the browser implementation map. The gate checks the required paths
and profiles separately from detached approval. A reviewed subset cannot
substitute for the complete inventory.

Independent code review by `/root/execution_review` and testing by
`/root/native_audit` were green on
`4b3dbe14aeda0ba14f8f62a778fa0b06b4ba8d6e`. All 228 Python tests passed.
The tester independently derived all 17 paths. Synthetic combined proof
with valid digest binding rejected a subset missing the native
`StudyFlowView.swift`, along with malformed or missing inventory settings.
[Independent test](../../evidence/P0-05-phase-mutation-source-scope/source-scope-verification.json)

The actual P0 approval remains unset. Fresh runtime reports, the combined
threshold and all mandatory phase criteria still apply.
