#!/bin/bash
set -euo pipefail
umask 077

if [[ $# -ne 2 ]]; then
    printf 'Usage: bash %s <output-directory> <revision>\n' "$0" >&2
    exit 2
fi

output=$(cd "$1" && pwd -P)
revision=$(git rev-parse --verify "$2^{commit}")
recorded_script='evidence/P0-06-locale-presentation/replay.sh'
if ! git show "$revision:$recorded_script" | cmp -s - "$0"; then
    printf 'Replay script must match revision %s\n' "$revision" >&2
    exit 2
fi

run=$(mktemp -d "$output/run.XXXXXXXX")
printf '%s\n' "$run"
printf '%s\n' "$revision" > "$run/revision.txt"
git rev-parse "$revision:Prototypes/Navigation" > "$run/source-tree.txt"
xcodebuild -version > "$run/xcode-version.txt"
mkdir "$run/source" "$run/evidence"
git archive "$revision:Prototypes/Navigation" | tar -x -C "$run/source"
git archive "$revision:evidence/P0-06-locale-presentation" LocalePresentationTests.swift LocalePresentationProbe.swift \
    | tar -x -C "$run/evidence"
base_test="$run/source/NativeUITests/NavigationStudyUITests.swift"
base_app="$run/source/PrototypeApp/NavigationStudyApp.swift"
printf '\n' >> "$base_test"
cat "$run/evidence/LocalePresentationTests.swift" >> "$base_test"
/usr/bin/python3 - "$base_app" <<'PY'
from pathlib import Path
import sys

app = Path(sys.argv[1])
source = app.read_text()
release_view = "#else\n            NavigationStudyView()\n#endif"
assert source.count(release_view) == 1
observed_view = release_view.replace("NavigationStudyView()", "NavigationStudyView().modifier(LocalePresentationProbe())")
app.write_text(source.replace(release_view, observed_view))
PY
printf '\n' >> "$base_app"
cat "$run/evidence/LocalePresentationProbe.swift" >> "$base_app"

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

device=$(xcrun simctl create 'Weight Loss P0 Locale Presentation' \
    com.apple.CoreSimulator.SimDeviceType.iPhone-13-mini com.apple.CoreSimulator.SimRuntime.iOS-27-2)
printf '%s\n' "$device" > "$run/device.txt"
xcrun simctl bootstatus "$device" -b > "$run/boot.log" 2>&1
xcodebuild -project "$run/source/NavigationStudy.xcodeproj" -scheme NavigationStudy \
    -configuration Release -destination "platform=iOS Simulator,id=$device" \
    -derivedDataPath "$run/DerivedData" ONLY_ACTIVE_ARCH=YES build-for-testing > "$run/build.log" 2>&1
xctestrun=$(find "$run/DerivedData/Build/Products" -maxdepth 1 -name '*.xctestrun' -print)
test -f "$xctestrun"
case_exit=0
xcodebuild test-without-building -xctestrun "$xctestrun" \
    -destination "platform=iOS Simulator,id=$device" -resultBundlePath "$run/result.xcresult" \
    -collect-test-diagnostics never -parallel-testing-enabled NO \
    '-only-testing:NavigationStudyUITests/NavigationStudyUITests/testLocalePresentationPreservesStudyRoutes' \
    > "$run/test.log" 2>&1 || case_exit=$?
printf '%s\n' "$case_exit" > "$run/exit.txt"
xcrun xcresulttool get test-results summary --path "$run/result.xcresult" > "$run/summary.json"
xcrun xcresulttool export attachments --path "$run/result.xcresult" --output-path "$run/attachments" > "$run/attachment-export.log"

mkdir "$run/app-observations"
if container=$(xcrun simctl get_app_container "$device" dev.local.NavigationStudy data 2> "$run/app-container.log"); then
    for mode in stock metric expanded rtl; do
        file="$container/Library/Caches/p0-locale-$mode.json"
        if test -f "$file"; then cp "$file" "$run/app-observations/$mode.json"; fi
    done
fi
if (( case_exit == 0 )); then
    observations="$run/app-observations"
    jq -es '
        def stock:
            .activeTimeZone == "America/Phoenix" and .locale == "en_US" and
            .decimalSeparator == "." and .decimalExample == "1.5" and
            .measurementSystem == "us" and .hourCycle == "oneToTwelve" and
            .firstWeekday == "sunday" and (.formattedTime | gsub("[\u00a0\u202f]"; " ")) == "3:37 PM";
        def metric:
            .activeTimeZone == "America/New_York" and .locale == "en_FR" and
            .decimalSeparator == "," and .decimalExample == "1,5" and
            .measurementSystem == "metric" and .hourCycle == "zeroToTwentyThree" and
            .firstWeekday == "monday" and .formattedTime == "15:37";
        length == 4 and map(.configuration) == ["stock", "metric", "expanded", "rtl"] and
        all(.[]; .fixtureInstant == 1794695820 and .fixtureZone == "America/Phoenix" and .viewLocale == .locale) and
        all(.[0:3][]; .layoutDirection == "ltr" and .uiKitDirection == "ltr") and
        (.[0] | stock and .doubleLengthRequested == false) and
        (.[1] | metric and .doubleLengthRequested == false) and
        (.[2] | stock and .doubleLengthRequested == true) and
        (.[3] | stock and .layoutDirection == "rtl" and .uiKitDirection == "rtl" and .doubleLengthRequested == false)
    ' "$observations/stock.json" "$observations/metric.json" "$observations/expanded.json" "$observations/rtl.json" \
        > "$run/app-observation-validation.txt" || exit 1
fi
tail -18 "$run/test.log"
exit "$case_exit"
