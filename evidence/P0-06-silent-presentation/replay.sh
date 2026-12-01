#!/bin/bash
set -euo pipefail
umask 077

if [[ $# -ne 3 ]]; then
    printf 'Usage: bash %s <output-directory> <revision> <stock|muted>\n' "$0" >&2
    exit 2
fi

output=$(cd "$1" && pwd -P)
revision=$(git rev-parse --verify "$2^{commit}")
mode=$3
case "$mode" in
    stock) method=testStockPresentationKeepsStudyActionsVisible ;;
    muted) method=testSilentPresentationKeepsStudyActionsVisible ;;
    *) exit 2 ;;
esac

recorded_script='evidence/P0-06-silent-presentation/replay.sh'
if ! git show "$revision:$recorded_script" | cmp -s - "$0"; then
    printf 'Replay script must match revision %s\n' "$revision" >&2
    exit 2
fi

run=$(mktemp -d "$output/run.XXXXXXXX")
printf '%s\n' "$run"
printf '%s\n' "$revision" > "$run/revision.txt"
printf '%s\n' "$mode" > "$run/configuration.txt"
git rev-parse "$revision:Prototypes/Navigation" > "$run/source-tree.txt"
xcodebuild -version > "$run/xcode-version.txt"
mkdir "$run/source" "$run/evidence"
git archive "$revision:Prototypes/Navigation" | tar -x -C "$run/source"
git archive "$revision:evidence" P0-06-system-accessibility-settings/AccessibilitySettingsTests.swift \
    P0-06-silent-presentation/SilentPresentationTests.swift P0-06-silent-presentation/SilentPresentationProbe.swift \
    | tar -x -C "$run/evidence"
base_test="$run/source/NativeUITests/NavigationStudyUITests.swift"
for supplement in "$run/evidence/P0-06-system-accessibility-settings/AccessibilitySettingsTests.swift" \
    "$run/evidence/P0-06-silent-presentation/SilentPresentationTests.swift"; do
    printf '\n' >> "$base_test"
    cat "$supplement" >> "$base_test"
done
/usr/bin/python3 - "$run/source/PrototypeApp/NavigationStudyApp.swift" <<'PY'
from pathlib import Path
import sys

app = Path(sys.argv[1])
source = app.read_text()
release_view = "#else\n            NavigationStudyView()\n#endif"
assert source.count(release_view) == 1
app.write_text(source.replace(release_view, release_view.replace("NavigationStudyView()", "NavigationStudyView().modifier(SilentPresentationProbe())")))
PY
printf '\n' >> "$run/source/PrototypeApp/NavigationStudyApp.swift"
cat "$run/evidence/P0-06-silent-presentation/SilentPresentationProbe.swift" >> "$run/source/PrototypeApp/NavigationStudyApp.swift"

device=''
stock_volume=''
restore_volume=false
report_audio() {
    local name=$1
    xcrun devicectl device info audio --device "$device" --timeout 8 --json-output "$run/$name.json" > "$run/$name.log" 2>&1 &&
        jq -er --arg id "$device" '.result | select(.deviceIdentifier == $id) | .volume | select(type == "number" and . >= 0 and . <= 100 and . == floor)' "$run/$name.json"
}
set_audio() {
    local level=$1 name=$2
    xcrun devicectl device settings audio --device "$device" --volume "$level" --timeout 8 \
        --json-output "$run/$name.json" > "$run/$name.log" 2>&1
}
expect_audio() {
    local name=$1 expected=$2 actual
    if ! actual=$(report_audio "$name"); then
        printf 'Cannot verify %s for simulator %s\n' "$name" "$device" >&2
        return 1
    fi
    if [[ "$actual" != "$expected" ]]; then
        printf 'Expected %s volume %s; simulator %s reported %s\n' "$name" "$expected" "$device" "$actual" >&2
        return 1
    fi
}
clean_up() {
    local original_exit=$? failed=0
    if [[ "$restore_volume" == true ]]; then
        if ! set_audio "$stock_volume" volume-restore-command || ! expect_audio volume-restored "$stock_volume"; then
            failed=1
        fi
    fi
    if [[ -n "$device" ]]; then
        xcrun simctl shutdown "$device" > "$run/shutdown.log" 2>&1 || true
        xcrun simctl delete "$device" > "$run/delete.log" 2>&1 || failed=1
    fi
    printf '%s\n' "$failed" > "$run/cleanup-exit.txt"
    if (( original_exit == 0 && failed != 0 )); then exit 1; fi
}
trap clean_up EXIT

device=$(xcrun simctl create 'Weight Loss P0 Silent Presentation' \
    com.apple.CoreSimulator.SimDeviceType.iPhone-17e com.apple.CoreSimulator.SimRuntime.iOS-27-2)
printf '%s\n' "$device" > "$run/device.txt"
xcrun simctl bootstatus "$device" -b > "$run/boot.log" 2>&1
if ! stock_volume=$(report_audio volume-stock) || (( stock_volume <= 0 )); then
    printf 'Simulator %s must report a positive stock volume\n' "$device" >&2
    exit 1
fi
expected_volume=$stock_volume
reduced=false
if [[ "$mode" == muted ]]; then
    restore_volume=true
    set_audio 0 volume-set-zero
    expected_volume=0
    reduced=true
fi

xcodebuild -project "$run/source/NavigationStudy.xcodeproj" -scheme NavigationStudy \
    -configuration Release -destination "platform=iOS Simulator,id=$device" \
    -derivedDataPath "$run/DerivedData" ONLY_ACTIVE_ARCH=YES build-for-testing > "$run/build.log" 2>&1
xctestrun=$(find "$run/DerivedData/Build/Products" -maxdepth 1 -name '*.xctestrun' -print)
test -f "$xctestrun"
expect_audio volume-before-study "$expected_volume" || exit 1
case_exit=0
xcodebuild test-without-building -xctestrun "$xctestrun" \
    -destination "platform=iOS Simulator,id=$device" -resultBundlePath "$run/result.xcresult" \
    -collect-test-diagnostics never -parallel-testing-enabled NO \
    "-only-testing:NavigationStudyUITests/NavigationStudyUITests/$method" \
    > "$run/test.log" 2>&1 || case_exit=$?
printf '%s\n' "$case_exit" > "$run/exit.txt"
xcrun xcresulttool get test-results summary --path "$run/result.xcresult" > "$run/summary.json"
xcrun xcresulttool export attachments --path "$run/result.xcresult" --output-path "$run/attachments" > "$run/attachment-export.log"
expect_audio volume-after-study "$expected_volume" || exit 1
if container=$(xcrun simctl get_app_container "$device" dev.local.NavigationStudy data 2> "$run/app-container.log") &&
    test -f "$container/Library/Caches/p0-silent-presentation.json"; then
    cp "$container/Library/Caches/p0-silent-presentation.json" "$run/app-observation.json"
fi
if (( case_exit == 0 )); then
    if ! test -f "$run/app-observation.json"; then
        printf 'Missing app process observation for simulator %s\n' "$device" >&2
        exit 1
    fi
    jq -e --arg mode "$mode" --argjson reduced "$reduced" '
        .configuration == $mode and .supportsHaptics == false and
        .reduceMotionUIKit == $reduced and .reduceMotionSwiftUI == $reduced and
        (.guestAudioSessionVolume | type == "number" and . >= 0 and . <= 1) and
        (.locale | type == "string" and length > 0) and (.timeZone | type == "string" and length > 0)
    ' "$run/app-observation.json" > "$run/app-observation-validation.txt" || exit 1
fi
tail -18 "$run/test.log"
exit "$case_exit"
