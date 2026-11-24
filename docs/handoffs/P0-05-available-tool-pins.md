# Task Handoff

- Task/package: P0-05-available-tool-pins / P0-05.
- Owner: /root; independent reviewer: contract_baseline.
- Result: four exact developer pins/probes selected for prototype work only;
  complete native/toolchain/phase acceptance remains blocked.
- No product requirement, production dependency or store/API migration changed.

`config/prototype-tools.lock.json` selects XcodeGen 2.46.0, SwiftLint 0.65.1,
SwiftFormat 0.64.7 and Deno 2.9.8 from the previously reviewed official artifacts.
It records source/release/archive/binary/license hashes, exact expected output and
portable cache paths relative to the real user home. All hashes and version
outputs were rechecked. These are available P0 developer tools, not a complete
Xcode/SDK/CI or production backend lock.

The existing doctor ran an externally generated local config with resolved
argument arrays. All four individual probes passed; aggregate readiness remained
**false**, exit 1, because the native/complete toolchain locks were deliberately
retained as unresolved. No global PATH/developer-directory change or new probe
engine/installer/P1 bootstrap code was introduced.

Actual evidence: `evidence/P0-05-available-tool-pins/verification.json`,
`doctor-subset.json`, `doctor-subset.txt` and independent review. The ordinary
PATH-based full doctor may still report cached tools unavailable by that route;
explicit verified cache commands and full native availability are different facts.

Next: use the selected exact binaries for prototype generation/formatting and
retain their full command/hash evidence. Complete native compatibility and the
remaining P0 gates before implementing P1's actual repository bootstrap/CI.
