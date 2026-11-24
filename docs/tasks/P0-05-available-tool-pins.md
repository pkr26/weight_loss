# Task Brief

- Task/package: P0-05-available-tool-pins / P0-05.
- Owner: /root; independent reviewer: contract_baseline after the actual probes.
- Baseline: reviewed cache candidates in `config/dependency-candidates.json` and
  `evidence/P0-05-tool-dependencies/artifact-verification.json`.
- Owned paths: `config/prototype-tools.lock.json`, this brief/matching handoff and
  `evidence/P0-05-available-tool-pins/`.

Select the four actually verified cached tools for P0 prototype-only commands,
retaining exact source/release/archive/binary/license hashes and portable paths
relative to the real user's home. Recheck every archive/binary hash and exact
version. Feed resolved local commands to the existing doctor with unresolved full
native/CI locks retained; a passing subset cannot become full toolchain success.

No production dependency or global PATH/developer-directory change; no new probe
engine, installer, Makefile or P1 bootstrap implementation. Source only trusted
reviewed metadata and use argument arrays. No purchase, native compatibility claim,
real data, new clinical rule, API/store migration or phase advancement. Complete
native/CI/dependency compatibility remains blocked at its actual named gates.
