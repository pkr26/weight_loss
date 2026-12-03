#!/bin/bash
set -euo pipefail
set -o noclobber
umask 077

if [[ $# != 2 && ! ( $# == 3 && $3 == --check ) ]]; then
    printf '%s\n' 'Use launch.sh CAMPAIGN INPUT-SHA256 [--check].' >&2
    exit 2
fi

run=$1
expected_inputs=$2
test "$run" = "$(cd -P -- "$run" && pwd -P)"
test "$(shasum -a 256 "$run/launch-inputs.sha256" | awk '{print $1}')" = "$expected_inputs"
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
repository=$(cat "$run/repository.txt")
seed=$(cat "$run/seed-device.txt")
kit="$run/mutantkit"

(cd "$run" && shasum -a 256 -c launch-inputs.sha256)
test "$(shasum -a 256 "$kit" | awk '{print $1}')" = b838653c3eb201e012127d945a236dddfd991c6f034eab69aca792d77ba08be3
test "$(xcodebuild -version)" = "$(cat "$run/xcode-version.txt")"
test -z "$(find "$run/Navigation" -type l -print -quit)"
test "$(find "$run/Navigation" -type f | wc -l | tr -d ' ')" = 22
"$kit" verify --project-root "$run/Navigation" --config "$run/mutantkit.yml" \
    --plan "$run/plan.json" --json | jq -e '.valid == true and .mutationCount == 2'

xcrun simctl list devices -j | jq -e --arg seed "$seed" '
    [.devices[][]] as $devices |
    ([$devices[] | select(.state == "Booted" or (.name | startswith("mutantkit-clone-")))] | length) == 0
    and ([.devices["com.apple.CoreSimulator.SimRuntime.iOS-27-2"][] |
        select(.udid == $seed and .isAvailable and .state == "Shutdown"
        and (.name | startswith("P0-05 Known Zero ")))] | length) == 1
' >/dev/null
for name in results.json exit.txt exited-at.txt cleanup-exit.txt campaign.log engine-pid.txt stock-retained launch-owner; do
    test ! -e "$run/$name" && test ! -L "$run/$name"
done
if [[ $# == 3 ]]; then exit 0; fi

mkdir -m 700 "$run/launch-owner"
cleanup() {
    local original_exit=$? cleanup_exit=0
    xcrun simctl shutdown "$seed" > "$run/seed-shutdown.log" 2>&1 || true
    xcrun simctl delete "$seed" > "$run/seed-delete.log" 2>&1 || cleanup_exit=1
    xcrun simctl list devices -j | jq --arg seed "$seed" '[.devices[][] | select(.udid == $seed)]' \
        > "$run/remaining-owned-device.json" || cleanup_exit=1
    jq -e 'length == 0' "$run/remaining-owned-device.json" >/dev/null || cleanup_exit=1
    printf '%s\n' "$cleanup_exit" > "$run/cleanup-exit.txt"
    if (( original_exit == 0 && cleanup_exit != 0 )); then return "$cleanup_exit"; fi
    return "$original_exit"
}
trap cleanup EXIT

xcrun simctl boot "$seed"
xcrun simctl bootstatus "$seed" -b > "$run/seed-bootstatus.log" 2>&1
xcrun simctl ui "$seed" appearance light
xcrun simctl ui "$seed" increase_contrast disabled
xcrun simctl ui "$seed" content_size large
(xcrun simctl ui "$seed" appearance && xcrun simctl ui "$seed" increase_contrast &&
    xcrun simctl ui "$seed" content_size) > "$run/seed-settings.txt"
test "$(cat "$run/seed-settings.txt")" = $'light\ndisabled\nlarge'
(cd "$run" && shasum -a 256 -c launch-inputs.sha256) > "$run/invocation-input-verification.txt"
xcrun simctl list devices -j | jq -e --arg seed "$seed" '
    [.devices[][]] as $devices |
    ([$devices[] | select(.state == "Booted") | .udid] == [$seed])
    and ([$devices[] | select(.name | startswith("mutantkit-clone-"))] | length == 0)
' >/dev/null
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/started-at.txt"
"$kit" run --project-root "$run/Navigation" --config "$run/mutantkit.yml" --plan "$run/plan.json" \
    --output "$run/results.json" --no-resume --require-healthy-host > "$run/campaign.log" 2>&1 &
engine_pid=$!
printf '%s\n' "$engine_pid" > "$run/engine-pid.txt"
python3 -B "$run/capture.py" --run "$run" --mutantkit "$kit" --repository "$repository" \
    > "$run/capture.stdout" 2> "$run/capture.stderr" &
capture_pid=$!
engine_exit=0
capture_exit=0
wait "$engine_pid" || engine_exit=$?
wait "$capture_pid" || capture_exit=$?
printf '%s\n' "$engine_exit" > "$run/exit.txt"
printf '%s\n' "$capture_exit" > "$run/capture-exit.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/exited-at.txt"
if (( engine_exit != 0 )); then exit "$engine_exit"; fi
exit "$capture_exit"
