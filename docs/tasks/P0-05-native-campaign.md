# P0-05 native mutation campaign

## Archived 19-test campaign brief

Run the reviewed 66-candidate inventory against the corrected study revision.
Keep the actual SwiftUI sources, test target and Xcode build inputs frozen.
Require a passing 19-test clean baseline and use the same effective configuration
for planning and running. An independent reviewer checks the binding and a
separate tester checks the baseline and classified outcomes.

The two simulator workers are isolated. Measure case coverage for selection
and retain raw observations. Run any unproven candidate against the full suite
before closing the inventory. A compiler error, timeout or infrastructure
failure supplies no behavioral kill. The mixed phase gate remains pending until
the entire inventory and all P0 acceptance evidence are reviewed.

## Fresh run on the reviewed simulator revision

The previous report has 41 assertion kills, 22 survivors, one uncovered
candidate and two infrastructure failures. It remains archived. The latest
native test revisions provide nine separately observed targeted kills from its
survivor set. Begin a fresh run with the final committed suite and no resumed
outcomes. Use an owned iPhone 17e seed in the iOS 27.2 runtime and confirm that
each worker has its own simulator destination.

Set `repository` to the repository root, `revision` to its reviewed commit,
`device` to the seed UDID and `mutantkit` to the pinned 1.3.2 binary.
Use a new scratch directory for each attempt. Check the MutantKit SHA-256
against [the tool pin](../../config/swift-mutation-tool.json).

```sh
campaign=$(mktemp -d "${TMPDIR:-/tmp}/p0-native-campaign.XXXXXXXX")
git -C "$repository" archive "${revision}:Prototypes/Navigation" > "$campaign/source.tar"
mkdir "$campaign/Navigation"
tar -xf "$campaign/source.tar" -C "$campaign/Navigation"
git -C "$repository" show "${revision}:config/mutation-plan.P0-native.yml" \
  | sed "s/__P0_SIMULATOR_UDID__/$device/" > "$campaign/mutantkit.yml"

"$mutantkit" config --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" --json
"$mutantkit" plan --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" --output "$campaign/plan.json"
"$mutantkit" verify --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" --plan "$campaign/plan.json" --json
"$mutantkit" run --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" --plan "$campaign/plan.json" \
  --output "$campaign/results.json" --no-resume
```

Before the run, compare the exact 66 IDs, source ranges and replacement bytes
against the [archived inventory](../../evidence/P0-05-swiftui-inventory/active-plan.json).
Retain the exact revision, source archive, resolved config, runtime and tool
identity, complete console output, baseline report, per-candidate receipts
and raw XCTest results. The current source has 26 test methods. Require all
declared tests to run and pass on the clean baseline. Verify the finished report
with `mutantkit verify-run` and its plan and evidence archive. Review assertion
attribution, including early-stop waves, against the actual failing XCTest
and the active source/build.

Run every uncovered or still unproven candidate explicitly against the full
suite, with no test selectors and a properly isolated build and test install.
Keep that fallback record beside the original runner report. A failed launch,
invalid result bundle, compile error, crash or timeout remains unresolved
until a qualified rerun. Preserve every survivor and its outcome.
