# P0-05 mixed mutation evidence gate

- Work package P0-05 under D033. LEAD owns implementation and separate agents own code review and testing.
- Scope includes the phase gate, mixed-report reader, and task evidence. The mixed gate consumes approved inventories and normalized reports. Report production and qualification on an actual native host are separate tasks.
- A complete mixed plan lists the exact disjoint source scope and component types. The gate recomputes Python candidates and checks Swift results against the separately frozen Swift inventory and current source, test and input hashes.
- The reviewed phase plan pins every component inventory. The canonical phase record pins both plan and report bytes only after independent review of scope, actual commands, runner provenance, baseline, and result classifications. The reader checks consistency and freshness. It cannot infer which failures were caused by behavioral assertions from exit codes or outcome labels alone.
- Missing, extra, duplicate, stale and infrastructure-failed evidence blocks advancement. Apply the existing strict greater-than-95% threshold once to the complete pooled counts. Historical Python-only CLI usage remains compatible.
- Verify with synthetic component fixtures and independent review and testing. Native SwiftUI and product implementation remain blocked until their own evidence passes.
- No health data, credentials, app schema changes or deployments are involved.
