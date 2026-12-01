# Implementation Evidence

Implementation tasks store bounded, synthetic-data evidence under their task ID here. Component-level native, simulator and local backend checks are recorded in their review and test documents; phase and release acceptance remain open.

Each evidence record must identify the work package, requirement/control IDs, commit/build, environment and OS/device where relevant, date, commands or manual steps, fixture version, actual result, remaining gaps, and reviewer. Sensitive production payloads, credentials, raw model conversations and real health records are forbidden.

Documentation validation results may be stored under `planning/`. They prove structural consistency of the playbook only. Concept screenshots in `output/qa/` verify the earlier HTML concepts and do not establish native application readiness.

Raw binary Xcode `.xcresult` bundles remain local and are excluded from Git.
Their locations, sizes and content digests are recorded in
[local-artifacts.json](local-artifacts.json); the index is not a remote archive
or a substitute for the raw results. The committed evidence retains the
available result summaries, command logs, assertion failures, screenshots,
independent reviews and probe sources. Paths to raw bundles in those records
describe the original local runs and will not exist in a fresh clone. Re-run
the documented tests to generate new raw results on another machine.
