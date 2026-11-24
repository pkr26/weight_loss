# Task Handoff: P0-06 prototype project refresh

- Task/package: P0-06-prototype-project-refresh / P0-06.
- Owner: `/root`; independent reviewer: `/root/security_review`.
- Result: verified project generation/static component only; native acceptance
  remains blocked. No product requirement or complete QA scenario is verified.

Added the `StudyPersistence` package product dependency in
`Prototypes/Navigation/project.yml` and regenerated the Xcode project/Info.plist
with the selected hash-verified XcodeGen2.46.0. Both SwiftUI files are members of
the unsigned app target, and both Foundation products are linked. iOS18, Swift6
strict concurrency and signing-disabled settings remain declared.

Actual evidence is in `evidence/P0-06-prototype-project-refresh/`: generation
exit0 with9 static checks,11 independent project/source-membership checks, and
the actual native-build failure. `xcodebuild` returned1 because the selected
developer directory is CommandLineTools and full Xcode is required. Neither
generation nor parsing establishes native semantic/runtime behavior.

There is no production schema/API/store or migration. The prototype receipt
library is separate from future domain persistence. Regenerate from YAML for
changes; do not patch the generated project manually. Current source/harness
hashes and root's independent43-scenario host check are recorded in the separate
study-choice-restoration packet. The Swift mutation campaign snapshots that
package and does not include the SwiftUI/native-test targets.

Next: obtain full compatible Xcode/SDK/runtime and run the actual native protocol,
UI/accessibility and representative-user checks. P0-05/P0-06 and whole-phase
mutation acceptance must pass before any P1–P8 advancement.

The later NAV11/15/16 fixture task edits the same two existing UI files and the
existing native-test source. It adds no file/target/package/YAML membership, so
regeneration was unnecessary. `protocol-fixtures/project-membership.json` under
this evidence packet verifies all three generation input/output hashes unchanged,
plist parsing and current source membership. Eleven native cases remain unrun.
The new UI source hashes/reviews belong to the separate protocol-fixtures packet;
the earlier generation/source-review checkpoint remains preserved.
