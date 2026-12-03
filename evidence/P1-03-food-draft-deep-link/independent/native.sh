#!/bin/bash
set -euo pipefail

repo=$1
expected=$2
out=$3
actual=$(git -C "$repo" rev-parse HEAD)
[[ "$actual" == "$expected" && -z $(git -C "$repo" status --porcelain) ]]
mkdir "$out"
printf '%s\n' "$actual" > "$out/revision.txt"

export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcodebuild -version > "$out/xcode.txt"
[[ $(cat "$out/xcode.txt") == $'Xcode 27.2\nBuild version 27B52' ]]
app_root="$repo/frontend"
(cd "$repo" && make generate && git diff --exit-code -- frontend && make plan-check) > "$out/project.log" 2>&1
[[ -z $(git -C "$repo" status --porcelain) ]]
runtime=com.apple.CoreSimulator.SimRuntime.iOS-27-2
xcrun simctl list runtimes -j | /usr/bin/python3 -B -c '
import json, sys
runtime, = [row for row in json.load(sys.stdin)["runtimes"] if row["identifier"] == sys.argv[1]]
assert runtime["buildversion"] == "24B8117" and runtime["isAvailable"]
print(runtime["identifier"], runtime["buildversion"])
' "$runtime" > "$out/runtime.txt"

device=$(xcrun simctl create "P1 Food link independent ${out##*/}" com.apple.CoreSimulator.SimDeviceType.iPhone-17e "$runtime")
cleanup() {
    result=$?
    xcrun simctl shutdown "$device" > "$out/shutdown.log" 2>&1 || true
    xcrun simctl delete "$device" > "$out/delete.log" 2>&1
    return "$result"
}
trap cleanup EXIT
printf '%s\n' "$device" > "$out/device.txt"
xcrun simctl boot "$device"
xcrun simctl bootstatus "$device" -b > "$out/boot.log"
xcrun simctl ui "$device" appearance light
xcrun simctl ui "$device" increase_contrast disabled
xcrun simctl ui "$device" content_size large
destination="platform=iOS Simulator,id=$device"
xcodebuild build-for-testing -project "$app_root/FastingApp.xcodeproj" -scheme FastingApp \
    -configuration Debug -destination "$destination" -derivedDataPath "$out/build" \
    -jobs 2 CODE_SIGNING_ALLOWED=NO > "$out/build.log" 2>&1
products="$out/build/Build/Products"
find "$products" -name FastingApp.app -type d > "$out/app-products.txt"
app=$(cat "$out/app-products.txt")
/usr/bin/python3 -B - "$app/Info.plist" <<'PY' > "$out/built-url-types.json"
import json, plistlib, sys
from pathlib import Path
plist = plistlib.loads(Path(sys.argv[1]).read_bytes())
assert plist["CFBundleIdentifier"] == "dev.local.FastingApp"
types = plist["CFBundleURLTypes"]
assert len(types) == 1, types
assert types[0]["CFBundleTypeRole"] == "Editor"
assert types[0]["CFBundleURLSchemes"] == ["dev.local.fastingapp"]
print(json.dumps(types, indent=2))
PY

test_runs=("$products/"*.xctestrun)
[[ ${#test_runs[@]} -eq 1 && -f "${test_runs[0]}" ]]
cases=(
    testColdFoodLinkPresentsDraftAfterGuestWelcome
    testWarmFoodLinkKeepsDraftAndReturnsToSettings
    testFoodLinkUsesOpenChooserAndRejectsQueryInput
    testSharedFoodDraftPreservesTabAndStackAcrossBothEntryPoints
)
selected=()
for test in "${cases[@]}"; do
    selected+=("-only-testing:FastingAppUITests/FastingAppLaunchTests/$test")
done

for attempt in 1 2; do
    code=0
    xcodebuild test-without-building -xctestrun "${test_runs[0]}" -destination "$destination" \
        -parallel-testing-enabled NO -resultBundlePath "$out/results.xcresult" "${selected[@]}" \
        > "$out/test.log" 2>&1 || code=$?
    printf '%s\n' "$code" > "$out/test.exit"
    if [[ $attempt != 1 || $code != 65 ]] ||
        ! rg -Fq 'Timed out waiting for AX loaded notification' "$out/test.log" ||
        rg -Fq 'Test Case ' "$out/test.log"; then
        break
    fi
    mv "$out/results.xcresult" "$out/ax-init.xcresult"
    mv "$out/test.log" "$out/ax-init.log"
    mv "$out/test.exit" "$out/ax-init.exit"
done
xcrun xcresulttool get test-results summary --path "$out/results.xcresult" > "$out/summary.json"
xcrun xcresulttool get test-results tests --path "$out/results.xcresult" > "$out/tests.json"
/usr/bin/python3 -B - "$out" "$device" "${cases[@]}" <<'PY'
import json, sys
from pathlib import Path
out = Path(sys.argv[1])
device = sys.argv[2]
expected = set(sys.argv[3:])
summary = json.loads((out / "summary.json").read_bytes())
assert summary["totalTestCount"] == len(expected)
assert summary["passedTests"] == len(expected) and summary["failedTests"] == 0
assert not summary["skippedTests"] and not summary["testFailures"]
assert int((out / "test.exit").read_text()) == 0
device_and_config, = summary["devicesAndConfigurations"]
observed = device_and_config["device"]
assert observed["deviceId"] == device and observed["modelName"] == "iPhone 17e"
assert observed["osBuildNumber"] == "24B8117"

def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node.get("children", []))

tests = json.loads((out / "tests.json").read_bytes())
cases = [node for node in walk(tests["testNodes"]) if node["nodeType"] == "Test Case"]
assert len(cases) == len(expected)
assert {item["name"].removesuffix("()") for item in cases} == expected
assert {item["result"] for item in cases} == {"Passed"}
print(json.dumps({"cases": sorted(expected), "runtime_warnings": summary["runtimeWarnings"]}, indent=2))
PY
[[ -z $(git -C "$repo" status --porcelain) ]]
