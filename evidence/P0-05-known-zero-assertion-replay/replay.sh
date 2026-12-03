#!/bin/bash
set -euo pipefail

repo=$(git rev-parse --show-toplevel)
revision=$(git -C "$repo" rev-parse --verify "${1:-HEAD}^{commit}")
scratch=$(mktemp -d /private/tmp/wl-known-zero-replay.XXXXXXXX)
printf 'Evidence directory %s\n' "$scratch"
printf '%s\n' "$revision" > "$scratch/revision.txt"

export DEVELOPER_DIR=${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}
xcodebuild -version > "$scratch/xcode-version.txt"
[[ $(cat "$scratch/xcode-version.txt") == $'Xcode 27.2\nBuild version 27B52' ]]
runtime=com.apple.CoreSimulator.SimRuntime.iOS-27-2
xcrun simctl list runtimes -j | /usr/bin/python3 -B -c '
import json, sys
runtime, = [item for item in json.load(sys.stdin)["runtimes"] if item["identifier"] == sys.argv[1]]
assert runtime["buildversion"] == "24B8117" and runtime["isAvailable"]
print(json.dumps(runtime, indent=2))
' "$runtime" > "$scratch/runtime.json"

mutantkit="$HOME/Library/Caches/weight-loss-dev-tools/mutantkit/1.3.2/unpacked/mutantkit-macos-arm64/mutantkit"
expected=$(git -C "$repo" show "$revision:config/swift-mutation-tool.json" | /usr/bin/python3 -B -c 'import json, sys; print(json.load(sys.stdin)["binary_sha256"])')
printf '%s  %s\n' "$expected" "$mutantkit" | shasum -a 256 -c > "$scratch/tool-check.txt"
"$mutantkit" --version > "$scratch/mutantkit-version.txt"

source="$scratch/Navigation"
mkdir "$source"
git -C "$repo" archive "$revision:Prototypes/Navigation" > "$scratch/source.tar"
tar -xf "$scratch/source.tar" -C "$source"

device=$(xcrun simctl create "P0 known-zero ${scratch##*.}" com.apple.CoreSimulator.SimDeviceType.iPhone-17e "$runtime")
cleanup() {
  xcrun simctl shutdown "$device" >/dev/null 2>&1 || true
  xcrun simctl delete "$device"
}
trap cleanup EXIT
printf '%s\n' "$device" > "$scratch/device.txt"
xcrun simctl boot "$device"
xcrun simctl bootstatus "$device" -b > "$scratch/boot.log"
xcrun simctl ui "$device" appearance light
xcrun simctl ui "$device" increase_contrast disabled
xcrun simctl ui "$device" content_size large

config="$scratch/mutantkit.yml"
git -C "$repo" show "$revision:config/mutation-plan.P0-native.yml" | sed "s/__P0_SIMULATOR_UDID__/$device/" > "$config"
"$mutantkit" plan --project-root "$source" --config "$config" --output "$scratch/plan.json"
"$mutantkit" verify --project-root "$source" --config "$config" --plan "$scratch/plan.json" --json > "$scratch/verify.json"
git -C "$repo" show "$revision:evidence/P0-05-refreshed-native-inventory/plan.json" > "$scratch/reviewed-plan.json"
/usr/bin/python3 -B - "$scratch/plan.json" "$scratch/reviewed-plan.json" <<'PY'
import json, sys
from pathlib import Path
plan, reviewed = (json.loads(Path(path).read_text()) for path in sys.argv[1:])
assert len(plan["mutations"]) == 67 and not plan["skipped"]
assert plan["mutations"] == reviewed["mutations"]
print("Matches all 67 reviewed candidates.")
PY

test_case=NavigationStudyUITests/NavigationStudyUITests/testKnownZeroPickerShowsRecordedValue
result_test_id="test://com.apple.xcode/NavigationStudy/$test_case"
regression=NavigationStudyUITests/NavigationStudyUITests/testDataStatusSeparatesMissingZeroQueueAndAcknowledgment
destination="platform=iOS Simulator,id=$device"

product_manifest() {
  /usr/bin/python3 -B - "$1" <<'PY'
import hashlib, json, sys
from pathlib import Path
root = Path(sys.argv[1])
for path in sorted(root.rglob("*")):
    name = str(path.relative_to(root))
    if path.is_symlink():
        print(json.dumps([name, "link", str(path.readlink())]))
    elif path.is_file():
        print(json.dumps([name, "file", hashlib.sha256(path.read_bytes()).hexdigest()]))
PY
}

for variant in stock mut_3c3330c3b4cfe423 mut_f3d452eac2dfb954; do
  output="$scratch/$variant"
  mkdir "$output"
  if [[ $variant == stock ]]; then
    project="$source"
    runs=(primary)
    selection=("-only-testing:$test_case" "-only-testing:$regression")
  else
    "$mutantkit" reproduce "$variant" --project-root "$source" --config "$config" --plan "$scratch/plan.json" > "$output/splice.log"
    project=$(sed -n 's/^Sandbox: \(.*\) (fresh)$/\1/p' "$output/splice.log")
    [[ -d "$project" && "$project" == */Navigation/.mutantkit/reproduce/sbx_* ]]
    runs=(primary repeat)
    selection=("-only-testing:$test_case")
  fi

  xcodebuild build-for-testing -project "$project/NavigationStudy.xcodeproj" -scheme NavigationStudy \
    -configuration Debug -destination "$destination" -derivedDataPath "$output/build" \
    CODE_SIGNING_ALLOWED=NO > "$output/build.log" 2>&1
  products="$output/build/Build/Products"
  xctestruns=("$products/"*.xctestrun)
  [[ ${#xctestruns[@]} -eq 1 && -f "${xctestruns[0]}" ]]
  product_manifest "$products" > "$output/products.jsonl"

  for run in "${runs[@]}"; do
    bundle="$output/$run.xcresult"
    for attempt in 1 2; do
      exit_code=0
      xcodebuild test-without-building -xctestrun "${xctestruns[0]}" -destination "$destination" \
        -parallel-testing-enabled NO -resultBundlePath "$bundle" "${selection[@]}" \
        > "$output/$run.log" 2>&1 || exit_code=$?
      printf '%s\n' "$exit_code" > "$output/$run.exit"
      if [[ $attempt == 1 && $exit_code == 65 ]] &&
        rg -Fq 'NavigationStudyUITests-Runner' "$output/$run.log" &&
        rg -Fq 'Timed out waiting for AX loaded notification' "$output/$run.log" &&
        ! rg -Fq 'Test Case ' "$output/$run.log"; then
        for extension in xcresult log exit; do
          mv "$output/$run.$extension" "$output/$run.ax-init-timeout.$extension"
        done
        printf '%s\n' "Retrying $variant $run after a pre-test accessibility initialization timeout."
      else
        break
      fi
    done
    product_manifest "$products" > "$output/$run.products.jsonl"
    cmp "$output/products.jsonl" "$output/$run.products.jsonl"
    xcrun xcresulttool get test-results summary --path "$bundle" > "$output/$run.summary.json"
    xcrun xcresulttool get test-results test-details --path "$bundle" --test-id "$result_test_id" > "$output/$run.detail.json"
    xcrun xcresulttool get test-results activities --path "$bundle" --test-id "$result_test_id" > "$output/$run.activities.json"
  done
done
