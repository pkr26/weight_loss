#!/bin/bash
set -euo pipefail
umask 077

if [[ $# -ne 4 ]]; then
    printf 'Usage: bash %s <output-directory> <revision> <light|dark> <normal|increased|combined>\n' "$0" >&2
    exit 2
fi

output=$(cd "$1" && pwd -P)
revision=$(git rev-parse --verify "$2^{commit}")
appearance=$3
case "$appearance" in light|dark) ;; *) exit 2 ;; esac
mode=$4
method=testCaptureStudyRouteContrast
expected_case=stock
flags_enabled=false
case "$mode" in
    normal) contrast=disabled ;;
    increased) contrast=enabled ;;
    combined)
        contrast=enabled
        method=testCaptureCombinedStudyRouteContrast
        expected_case=combined
        flags_enabled=true
        ;;
    *) exit 2 ;;
esac

recorded_script='evidence/P0-06-route-contrast/replay.sh'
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
    P0-06-system-accessibility-settings/AccessibilitySettingsProbe.swift \
    P0-06-route-contrast/RouteContrastTests.swift P0-06-route-contrast/MeasureRouteContrast.swift \
    | tar -x -C "$run/evidence"
base_test="$run/source/NativeUITests/NavigationStudyUITests.swift"
base_app="$run/source/PrototypeApp/NavigationStudyApp.swift"
for supplement in "$run/evidence/P0-06-system-accessibility-settings/AccessibilitySettingsTests.swift" \
    "$run/evidence/P0-06-route-contrast/RouteContrastTests.swift"; do
    printf '\n' >> "$base_test"
    cat "$supplement" >> "$base_test"
done
/usr/bin/python3 - "$base_app" <<'PY'
from pathlib import Path
import sys

app = Path(sys.argv[1])
source = app.read_text()
release_view = "#else\n            NavigationStudyView()\n#endif"
assert source.count(release_view) == 1
observed_view = release_view.replace("NavigationStudyView()", "NavigationStudyView().modifier(AccessibilitySettingsProbe())")
app.write_text(source.replace(release_view, observed_view))
PY
printf '\n' >> "$base_app"
cat "$run/evidence/P0-06-system-accessibility-settings/AccessibilitySettingsProbe.swift" >> "$base_app"
xcrun swiftc -O "$run/evidence/P0-06-route-contrast/MeasureRouteContrast.swift" -o "$run/measure-route-contrast"

device=''
clean_up() {
    local original_exit=$? failed=0
    if [[ -n "$device" ]]; then
        xcrun simctl shutdown "$device" > "$run/shutdown.log" 2>&1 || true
        xcrun simctl delete "$device" > "$run/delete.log" 2>&1 || failed=1
    fi
    printf '%s\n' "$failed" > "$run/cleanup-exit.txt"
    if (( original_exit == 0 && failed != 0 )); then exit 1; fi
}
trap clean_up EXIT

device=$(xcrun simctl create 'Weight Loss P0 Route Contrast' \
    com.apple.CoreSimulator.SimDeviceType.iPhone-17e com.apple.CoreSimulator.SimRuntime.iOS-27-2)
printf '%s\n' "$device" > "$run/device.txt"
xcrun simctl bootstatus "$device" -b > "$run/boot.log" 2>&1
xcrun simctl ui "$device" appearance "$appearance"
xcrun simctl ui "$device" increase_contrast "$contrast"
read_settings() {
    local timing=$1
    xcrun simctl ui "$device" appearance > "$run/appearance-$timing.txt" &&
        xcrun simctl ui "$device" increase_contrast > "$run/contrast-$timing.txt" &&
        xcrun simctl ui "$device" content_size > "$run/text-size-$timing.txt" &&
        test "$(cat "$run/appearance-$timing.txt")" = "$appearance" &&
        test "$(cat "$run/contrast-$timing.txt")" = "$contrast" &&
        test "$(cat "$run/text-size-$timing.txt")" = large
}
read_settings before || exit 1
xcodebuild -project "$run/source/NavigationStudy.xcodeproj" -scheme NavigationStudy \
    -configuration Release -destination "platform=iOS Simulator,id=$device" \
    -derivedDataPath "$run/DerivedData" ONLY_ACTIVE_ARCH=YES build-for-testing > "$run/build.log" 2>&1
xctestrun=$(find "$run/DerivedData/Build/Products" -maxdepth 1 -name '*.xctestrun' -print)
test -f "$xctestrun"
case_exit=0
xcodebuild test-without-building -xctestrun "$xctestrun" \
    -destination "platform=iOS Simulator,id=$device" -resultBundlePath "$run/result.xcresult" \
    -collect-test-diagnostics never -parallel-testing-enabled NO \
    "-only-testing:NavigationStudyUITests/NavigationStudyUITests/$method" \
    > "$run/test.log" 2>&1 || case_exit=$?
printf '%s\n' "$case_exit" > "$run/exit.txt"
xcrun xcresulttool get test-results summary --path "$run/result.xcresult" > "$run/summary.json"
xcrun xcresulttool export attachments --path "$run/result.xcresult" --output-path "$run/attachments" > "$run/attachment-export.log"
read_settings after || exit 1
if container=$(xcrun simctl get_app_container "$device" dev.local.NavigationStudy data 2> "$run/app-container.log") &&
    test -f "$container/Library/Caches/p0-accessibility-$expected_case.json"; then
    cp "$container/Library/Caches/p0-accessibility-$expected_case.json" "$run/app-observation.json"
fi
contrast_exit=0
"$run/measure-route-contrast" "$run/attachments" > "$run/contrast-measurements.json" 2> "$run/measurement-errors.txt" || contrast_exit=$?
printf '%s\n' "$contrast_exit" > "$run/measurement-exit.txt"
tail -18 "$run/test.log"
if (( case_exit != 0 )); then exit "$case_exit"; fi
jq -e --arg test_case "$expected_case" --argjson enabled "$flags_enabled" '
    .testCase == $test_case and .boldText == $enabled and .swiftUIBoldText == $enabled and
    .differentiateWithoutColor == $enabled and .swiftUIDifferentiateWithoutColor == $enabled
' "$run/app-observation.json" > "$run/app-observation-validation.txt" || exit 1
if (( contrast_exit != 0 )); then cat "$run/measurement-errors.txt" >&2; fi
exit "$contrast_exit"
