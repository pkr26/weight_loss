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

The original report has 41 assertion kills, 22 survivors, one uncovered
candidate and two infrastructure failures. It remains archived. The subsequent
run on `11be06f` used one simulator lane because MutantKit 1.3.2 disables
the simulator pool when `testBatchSize` is set. It ended after 26 of its 66
outcomes as the application and tests changed. Rediscover the inventory from
the latest reviewed source and start with no resumed outcomes.
[Interrupted result](../../evidence/P0-05-native-superseded/terminal-report.json)

Keep the reference profile, isolated strategy, two workers and simulator
pool enabled. Omit `testBatchSize` so the pinned runner can provide a second
owned simulator. Use a dedicated iPhone 17e seed in the iOS 27.2 runtime.
Use the reviewed template with `execution.retestKilledMutants` enabled.
Generate the plan with that same resolved configuration so the terminal
archive verifier can bind its full configuration and confirmation policy.
The runner can reap orphan clones. Stop before launching it if any
`mutantkit-clone-` simulator that could be reaped is unowned or its ownership
is unverified. Confirm allocation using the console and distinct
simulator destinations in the actual run evidence. Retain a single-lane
fallback as observed if the runner cannot create the pool.

Set `repository` to the repository root, `revision` to its reviewed commit
and `device` to the seed UDID. Use the pinned 1.3.2 binary at the
launcher's cache path.
Run the blocks in a dedicated Bash script, preserving the variables between
steps. Use a new scratch directory for each attempt. The example checks the
MutantKit SHA-256 against the pin and requires a clean clone list.
[Tool pin](../../config/swift-mutation-tool.json)

```sh
set -euo pipefail
mutantkit="$HOME/Library/Caches/weight-loss-dev-tools/mutantkit/1.3.2/unpacked/mutantkit-macos-arm64/mutantkit"
[[ "$device" =~ ^[[:xdigit:]]{8}(-[[:xdigit:]]{4}){3}-[[:xdigit:]]{12}$ ]] || {
  printf '%s\n' 'A simulator UDID is required.' >&2
  exit 1
}
expected_tool_sha=$(git -C "$repository" show "${revision}:config/swift-mutation-tool.json" |
  jq -er '.binary_sha256')
actual_tool_sha=$(shasum -a 256 "$mutantkit" | cut -d ' ' -f 1)
[[ "$actual_tool_sha" == "$expected_tool_sha" ]] || {
  printf '%s\n' 'The MutantKit executable does not match the pin.' >&2
  exit 1
}
xcrun simctl list devices -j |
  jq -e '[.devices[][] | select(.name | startswith("mutantkit-clone-"))] | length == 0'

campaign=$(mktemp -d "${TMPDIR:-/tmp}/p0-native-campaign.XXXXXXXX")
campaign=$(CDPATH= cd -P -- "$campaign" && pwd -P)
git -C "$repository" archive "${revision}:Prototypes/Navigation" > "$campaign/native-source.tar"
mkdir "$campaign/Navigation"
tar -xf "$campaign/native-source.tar" -C "$campaign/Navigation"
git -C "$repository" show "${revision}:config/mutation-plan.P0-native.yml" > "$campaign/template.yml"
sed "s/__P0_SIMULATOR_UDID__/$device/" "$campaign/template.yml" > "$campaign/mutantkit.yml"
sed -n 's|^[[:space:]]*func \(test[[:alnum:]_]*\)().*|NavigationStudyUITests/NavigationStudyUITests/\1|p' \
  "$campaign/Navigation/NativeUITests/NavigationStudyUITests.swift" |
  LC_ALL=C sort > "$campaign/declared-debug-tests.txt"
xcrun simctl list runtimes -j |
  jq -e '.runtimes[] | select(.identifier == "com.apple.CoreSimulator.SimRuntime.iOS-27-2"
    and .buildversion == "24B8117" and .isAvailable)' > "$campaign/runtime.json"

"$mutantkit" config --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" --json > "$campaign/config-validation.json"
"$mutantkit" plan --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" --output "$campaign/plan.json"
"$mutantkit" verify --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" --plan "$campaign/plan.json" --json > "$campaign/plan-verification.json"
```

Before the run, review the three source paths and all discovered IDs, source
ranges and replacement bytes. Compare unchanged source points against the
[archived inventory](../../evidence/P0-05-swiftui-inventory/active-plan.json).
The revised navigation view requires freshly resolved points. Start the run
after the inventory review and successful plan verification.
Compare the resolved YAML with the exact reviewed template and seed. The
runner's plan compatibility check can omit settings such as test targets.
After the seed boots, compare the complete working build tree with a second
extraction of the frozen source archive. Include the XCTest sources, generated
project and scheme, and linked state and persistence packages. Check for
preexisting MutantKit clones again immediately before invocation. Preserve a
host-health refusal as a pre-baseline attempt, then retry from fresh inputs
when the owned seed has settled and the host can pass the same gate. Finish
independent stock execution and release its owned simulator before invoking
the mutation campaign. The pinned health guard requires a single booted
simulator at invocation. Keep unrelated processes and simulators outside the
campaign cleanup.

```sh
printf '%s\n' "$repository" > "$campaign/repository.txt"
printf '%s\n' "$revision" > "$campaign/revision.txt"
printf '%s\n' "$device" > "$campaign/seed-device.txt"
printf '%s\n' "$expected_tool_sha" > "$campaign/tool-sha256.txt"
git -C "$repository" rev-parse "${revision}:Prototypes/Navigation" > "$campaign/source-tree.txt"
xcodebuild -version > "$campaign/xcode-version.txt"
shasum -a 256 "$campaign/"{native-source.tar,mutantkit.yml,plan.json,declared-debug-tests.txt,runtime.json} \
  > "$campaign/input-sha256.txt"
cp "$repository/evidence/P0-05-native-current-preflight/approved-launcher.sh" "$campaign/launch.sh"
bash "$campaign/launch.sh" "$campaign"
```

From a second shell in the repository, set `campaign` to the absolute
directory printed by the launcher. After `campaign.log` shows its first
per-test coverage counter, run the capture. This
opens the completed baseline result and pre-test product clone.
Keep the capture alongside the campaign. Check its original workspace,
result and xctestrun paths and the retained input hashes against the
terminal report. Replay the engine's product digest using the
retained clean copy before admitting the baseline.
[Capture task](P0-05-native-confirmed-campaign.md)

```sh
: "${campaign:?Set the campaign directory printed by the launcher}"
repository=$(git rev-parse --show-toplevel)
mutantkit="$HOME/Library/Caches/weight-loss-dev-tools/mutantkit/1.3.2/unpacked/mutantkit-macos-arm64/mutantkit"
python3 -B "$repository/evidence/P0-05-native-confirmed-campaign/capture-baseline.py" \
  --run "$campaign" --output "$campaign/baseline-retained" --mutantkit "$mutantkit"
```

Retain the exact revision, source archive, resolved config, runtime and tool
identity, complete console output, baseline report, per-candidate receipts
and raw XCTest results. Record the test identifiers from
`NavigationStudyUITests` in the frozen revision. Compare them with the clean
baseline and require every test to run and pass. Verify the finished report
with the same resolved YAML, plan and evidence archive. Review assertion
attribution against the failing XCTest and the active source and build. Read
the raw XCTest bundles only after the runner has finished writing them. Set
`archive` to the completed report's evidence archive directory.

```sh
verify_exit=0
"$mutantkit" verify-run --project-root "$campaign/Navigation" \
  --config "$campaign/mutantkit.yml" "$campaign/results.json" \
  --plan "$campaign/plan.json" --evidence "$archive" --json \
  > "$campaign/terminal-verification.json" || verify_exit=$?
printf '%s\n' "$verify_exit" > "$campaign/terminal-verification-exit.txt"
```

Bind the retained 29-method baseline and pristine build to the
completed engine report before admitting baseline evidence.
[Terminal baseline binding and replay](../../evidence/P0-05-native-baseline-binding/README.md)

Reconcile candidate IDs across the plan, terminal result and sealed archive
manifest. Require each raw observation to reverify against its planned point.
Preserve any mismatch, missing observation, partial verification or archive
integrity error. For a proposed kill, use the retained XCResult summary and
test details to identify the named product assertion, confirm the same test
passed on the clean build, and bind the failure to the applied source bytes
and test build. An engine outcome or exit code alone supplies no assertion
evidence.

The [reviewed terminal controls](../../evidence/P0-05-native-current-preflight/terminal-tools/independent-review.json)
derive their input paths from the finished launcher directory. The
reconciler records incomplete archive and verifier checks. The collector
exports the retained XCTest assertions for independent inspection and
keeps malformed or mismatched bundles unavailable. Their reports leave
all rows unadmitted and the phase score empty.

```sh
controls="$repository/evidence/P0-05-native-current-preflight/terminal-tools"
expected_methods=$(wc -l < "$campaign/declared-debug-tests.txt")
reconcile_exit=0
python3 "$controls/reconcile-sealed-native.py" --run "$campaign" \
  --expected-baseline-tests "$expected_methods" \
  > "$campaign/terminal-reconciliation.json" || reconcile_exit=$?
printf '%s\n' "$reconcile_exit" > "$campaign/terminal-reconciliation-exit.txt"
python3 "$controls/collect-native-assertions.py" --run "$campaign" \
  --output "$campaign/assertion-audit"
```

Run every uncovered or still unproven candidate explicitly against the full
frozen suite, with no test selectors and a properly isolated build and test
install. Reconcile the candidate once in the normalized inventory after the
fallback, retaining both raw records.
A failed launch, invalid result bundle, compile error, crash or timeout
remains unresolved until a qualified rerun. Preserve every survivor and its
outcome.
