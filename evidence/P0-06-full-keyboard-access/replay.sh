#!/bin/bash
set -euo pipefail
umask 077

if [[ $# -lt 3 || $# -gt 4 ]]; then
    printf 'Usage: bash %s <output-directory> <revision> <test-method> [verified-idb-directory]\n' "$0" >&2
    exit 2
fi

output=$(cd "$1" && pwd -P)
revision=$(git rev-parse --verify "$2^{commit}")
method=$3
recorded_script='evidence/P0-06-full-keyboard-access/replay.sh'
if ! git show "$revision:$recorded_script" | cmp -s - "$0"; then
    printf 'Replay script must match revision %s\n' "$revision" >&2
    exit 2
fi
case "$method" in
    testFullKeyboardAccessReachesAndActivatesEnd|testKeyboardEventsCanOpenAStudyLayout)
        [[ $# -eq 3 ]] || exit 2
        vendor=''
        ;;
    testFullKeyboardAccessWithSimulatorHID|testSimulatorHIDStockAndPrintableControls)
        [[ $# -eq 4 ]] || exit 2
        vendor=$(cd "$4" && pwd -P)
        test -x "$vendor/companion/idb_companion"
        schema="$vendor/site-packages/idb/grpc/idb_pb2.py"
        actual_companion=$(shasum -a 256 < "$vendor/companion/idb_companion")
        actual_schema=$(shasum -a 256 < "$schema")
        test "${actual_companion%% *}" = 7ef994b685f2b675a00b8c3ed7390db4e73fb526aedd36e3cfba3cae446f01e5
        test "${actual_schema%% *}" = 0617f5e20559e15fc10a86e87b5a04e910169986369ced08c351f2f9d29e32e7
        ;;
    *) exit 2 ;;
esac

execution=$(mktemp -d "$output/run.XXXXXXXX")
printf '%s\n' "$execution"
git rev-parse "$revision:Prototypes/Navigation" > "$execution/source-tree.txt"
printf '%s\n' "$revision" > "$execution/revision.txt"
if [[ -n "$vendor" ]]; then
    printf '%s  companion/idb_companion\n%s  site-packages/idb/grpc/idb_pb2.py\n' \
        "${actual_companion%% *}" "${actual_schema%% *}" > "$execution/vendor-sha256.txt"
fi
mkdir "$execution/source" "$execution/evidence"
git archive "$revision:Prototypes/Navigation" | tar -x -C "$execution/source"
git archive "$revision:evidence" P0-06-system-accessibility-settings/AccessibilitySettingsTests.swift \
    P0-06-full-keyboard-access/FullKeyboardAccessTests.swift P0-06-full-keyboard-access/SimulatorHIDProbes.swift \
    P0-06-full-keyboard-access/hid-probe-client.py | tar -x -C "$execution/evidence"
base_test="$execution/source/NativeUITests/NavigationStudyUITests.swift"
probes="$execution/evidence/P0-06-full-keyboard-access"
for supplement in "$execution/evidence/P0-06-system-accessibility-settings/AccessibilitySettingsTests.swift" \
    "$probes/FullKeyboardAccessTests.swift" "$probes/SimulatorHIDProbes.swift"; do
    printf '\n' >> "$base_test"
    cat "$supplement" >> "$base_test"
done

device=''
socket_directory=''
companion_pid=''
listener_pid=''
clean_up() {
    local original_exit=$? failed=0 pid
    for pid in "$listener_pid" "$companion_pid"; do
        if [[ -n "$pid" ]]; then kill "$pid" 2>/dev/null || true; fi
    done
    for pid in "$listener_pid" "$companion_pid"; do
        if [[ -n "$pid" ]]; then wait "$pid" 2>/dev/null || true; fi
    done
    if [[ -n "$device" ]]; then
        xcrun simctl shutdown "$device" > "$execution/shutdown.log" 2>&1 || true
        xcrun simctl delete "$device" > "$execution/delete.log" 2>&1 || failed=1
    fi
    if [[ -n "$socket_directory" ]]; then
        rm -f "$socket_directory/hid.sock" || failed=1
        rmdir "$socket_directory" || failed=1
    fi
    printf '%s\n' "$failed" > "$execution/cleanup-exit.txt"
    if (( original_exit == 0 && failed != 0 )); then exit 1; fi
}
trap clean_up EXIT

device=$(xcrun simctl create 'Weight Loss P0 Full Keyboard Access' \
    com.apple.CoreSimulator.SimDeviceType.iPhone-13-mini com.apple.CoreSimulator.SimRuntime.iOS-27-2)
printf '%s\n' "$device" > "$execution/device.txt"
xcrun simctl bootstatus "$device" -b > "$execution/boot.log" 2>&1
for setting in content_size appearance increase_contrast; do
    xcrun simctl ui "$device" "$setting" > "$execution/$setting.txt"
done
xcodebuild -project "$execution/source/NavigationStudy.xcodeproj" -scheme NavigationStudy \
    -configuration Release -destination "platform=iOS Simulator,id=$device" \
    -derivedDataPath "$execution/DerivedData" ONLY_ACTIVE_ARCH=YES build-for-testing > "$execution/build.log" 2>&1
xctestrun=$(find "$execution/DerivedData/Build/Products" -maxdepth 1 -name '*.xctestrun' -print)
test -f "$xctestrun"

listen_for_runner() {
    local runner='' request name action acknowledgement attempt
    for (( attempt=0; attempt<300; attempt++ )); do
        if runner=$(xcrun simctl get_app_container "$device" dev.local.NavigationStudyUITests.xctrunner data 2>/dev/null); then break; fi
        sleep .2
    done
    test -d "$runner"
    while true; do
        for request in "$runner"/Library/Caches/p0-keyboard-request-*; do
            test -f "$request" || continue
            name=${request##*/p0-keyboard-request-}
            case "$name" in
                layout-snapshot|[1-8]-tab|[1-8]-space|stock-snapshot|stock-tab|stock-shift-tab|stock-help|stock-escape|printable-a|printable-b) ;;
                *) printf 'Unexpected test runner request %q\n' "$name" >&2; return 1 ;;
            esac
            acknowledgement="$runner/Library/Caches/p0-keyboard-ack-$name"
            test ! -f "$acknowledgement" || continue
            action=${name#*-}
            if [[ "$action" != snapshot ]]; then
                PYTHONNOUSERSITE=1 PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python \
                    PYTHONPATH="$vendor/site-packages" /usr/bin/python3 "$probes/hid-probe-client.py" \
                    "$socket_directory/hid.sock" "$action" "$execution/hid/$name"
            fi
            sleep .2
            xcrun simctl io "$device" screenshot "$execution/hid/$name.png"
            touch "$acknowledgement"
        done
        sleep .1
    done
}

if [[ -n "$vendor" ]]; then
    socket_directory=$(mktemp -d /tmp/weightloss-p0-hid.XXXXXXXX)
    mkdir "$execution/hid"
    "$vendor/companion/idb_companion" --udid "$device" --only simulator --terminate-offline true \
        --grpc-domain-sock "$socket_directory/hid.sock" --log-hid-details true > "$execution/companion.log" 2>&1 &
    companion_pid=$!
    for (( attempt=0; attempt<100; attempt++ )); do
        if [[ -S "$socket_directory/hid.sock" ]]; then break; fi
        kill -0 "$companion_pid"
        sleep .1
    done
    test -S "$socket_directory/hid.sock"
    listen_for_runner > "$execution/listener.log" 2>&1 &
    listener_pid=$!
fi

case_exit=0
xcodebuild test-without-building -xctestrun "$xctestrun" \
    -destination "platform=iOS Simulator,id=$device" -resultBundlePath "$execution/result.xcresult" \
    -collect-test-diagnostics never -parallel-testing-enabled NO \
    "-only-testing:NavigationStudyUITests/NavigationStudyUITests/$method" \
    > "$execution/test.log" 2>&1 || case_exit=$?
printf '%s\n' "$case_exit" > "$execution/exit.txt"
xcrun xcresulttool get test-results summary --path "$execution/result.xcresult" > "$execution/summary.json"
tail -16 "$execution/test.log"
exit "$case_exit"
