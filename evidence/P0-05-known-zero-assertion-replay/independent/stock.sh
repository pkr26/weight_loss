#!/bin/bash
set -euo pipefail

source_tree=$1
result_dir=$2
revision=$(git -C "$source_tree" rev-parse HEAD)
[[ "$revision" == 347dadf89470b6d859da4bbea51583b31f4bef03 ]]
[[ -z $(git -C "$source_tree" status --porcelain) ]]
mkdir "$result_dir"
printf '%s\n' "$revision" > "$result_dir/revision.txt"
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcodebuild -version > "$result_dir/xcode-version.txt"
[[ $(cat "$result_dir/xcode-version.txt") == $'Xcode 27.2\nBuild version 27B52' ]]
runtime=com.apple.CoreSimulator.SimRuntime.iOS-27-2
xcrun simctl list runtimes -j | /usr/bin/python3 -B -c '
import json, sys
runtime, = [value for value in json.load(sys.stdin)["runtimes"] if value["identifier"] == sys.argv[1]]
assert runtime["buildversion"] == "24B8117" and runtime["isAvailable"]
print(runtime["identifier"], runtime["buildversion"])
' "$runtime" > "$result_dir/runtime.txt"

device=$(xcrun simctl create "P0 independent focused stock" com.apple.CoreSimulator.SimDeviceType.iPhone-17e "$runtime")
cleanup() {
    xcrun simctl shutdown "$device" > "$result_dir/shutdown.log" 2>&1 || true
    xcrun simctl delete "$device" > "$result_dir/delete.log" 2>&1
}
trap cleanup EXIT
printf '%s\n' "$device" > "$result_dir/device.txt"
xcrun simctl boot "$device"
xcrun simctl bootstatus "$device" -b > "$result_dir/boot.log"
xcrun simctl ui "$device" appearance light
xcrun simctl ui "$device" increase_contrast disabled
xcrun simctl ui "$device" content_size large

destination="platform=iOS Simulator,id=$device"
xcodebuild build-for-testing \
    -project "$source_tree/Prototypes/Navigation/NavigationStudy.xcodeproj" -scheme NavigationStudy \
    -configuration Debug -destination "$destination" -derivedDataPath "$result_dir/build" \
    CODE_SIGNING_ALLOWED=NO > "$result_dir/build.log" 2>&1
products="$result_dir/build/Build/Products"
xctestruns=("$products/"*.xctestrun)
[[ ${#xctestruns[@]} -eq 1 && -f "${xctestruns[0]}" ]]
manifest() {
    /usr/bin/python3 -B - "$1" "$2" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from classify import product_manifest
for record in product_manifest(Path(sys.argv[2])):
    print(json.dumps(record))
PY
}
helper_dir=$(cd "$(dirname "$0")" && pwd)
manifest "$helper_dir" "$products" > "$result_dir/before.jsonl"
for attempt in 1 2; do
    code=0
    xcodebuild test-without-building -xctestrun "${xctestruns[0]}" -destination "$destination" \
        -parallel-testing-enabled NO -resultBundlePath "$result_dir/primary.xcresult" \
        -only-testing:NavigationStudyUITests/NavigationStudyUITests/testKnownZeroPickerShowsRecordedValue \
        > "$result_dir/primary.log" 2>&1 || code=$?
    printf '%s\n' "$code" > "$result_dir/primary.exit"
    if [[ $attempt != 1 || $code != 65 ]] ||
        ! rg -Fq 'Timed out waiting for AX loaded notification' "$result_dir/primary.log" ||
        rg -Fq 'Test Case ' "$result_dir/primary.log"; then
        break
    fi
    for suffix in xcresult log exit; do
        mv "$result_dir/primary.$suffix" "$result_dir/primary.ax-init-timeout.$suffix"
    done
done
manifest "$helper_dir" "$products" > "$result_dir/after.jsonl"
cmp "$result_dir/before.jsonl" "$result_dir/after.jsonl"
/usr/bin/python3 -B - "$helper_dir" "$result_dir" "$device" <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from classify import check_bundle
print(json.dumps(check_bundle(Path(sys.argv[2]), "primary", {}, True, sys.argv[3], False), indent=2))
PY
[[ -z $(git -C "$source_tree" status --porcelain) ]]
