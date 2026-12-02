#!/bin/bash
set -euo pipefail
set -o noclobber
umask 077

if [[ $# != 1 && ! ( $# == 2 && $2 == --check ) ]]; then
    printf '%s\n' 'Use launch.sh CAMPAIGN [--check].' >&2
    exit 2
fi

run=$1
test "$run" = "$(cd -P -- "$run" && pwd -P)"
test "$(find "$run" -type l | wc -l | tr -d ' ')" = 0
repository=$(cat "$run/repository.txt")
scope="$repository/evidence/P0-05-native-focused-identity"
kit="$HOME/Library/Caches/weight-loss-dev-tools/mutantkit/1.3.2/unpacked/mutantkit-macos-arm64/mutantkit"
seed=39551023-CC38-4DFE-93AD-70A2CE873CD3
test "$(cat "$run/seed-device.txt")" = "$seed"
test "$(shasum -a 256 "$kit" | awk '{print $1}')" = b838653c3eb201e012127d945a236dddfd991c6f034eab69aca792d77ba08be3
test "$(shasum -a 256 "$run/launch-inputs.sha256" | awk '{print $1}')" = 5db1861723f834352f57ccfeaea0389eb946e4197a7105e72118947e8a1d303e
test "$(shasum -a 256 "$scope/capture.py" | awk '{print $1}')" = f52190f738cebc25e1e1abc21727d4567723154ccbf60d75792261c01726542b
(cd "$run" && shasum -a 256 -c launch-inputs.sha256)
test "$(find "$run/Navigation" -type l | wc -l | tr -d ' ')" = 0
test "$(find "$run/Navigation" -type f | wc -l | tr -d ' ')" = 22
jq -e '.planID == "plan_46fc37452de59e39" and (.mutations | length) == 1 and .mutations[0].id == "mut_e693b770de5dc684"' "$run/plan.json" > /dev/null
"$kit" verify --project-root "$run/Navigation" --config "$run/mutantkit.yml" --plan "$run/plan.json" --json |
    jq -e '.valid == true and .compatibility == "match" and .mutationCount == 1 and .planID == "plan_46fc37452de59e39"'
xcrun simctl list devices -j |
    jq -e --arg seed "$seed" '[.devices[][] | select(.udid == $seed and .isAvailable and .state == "Shutdown")] | length == 1'
for output in results.json started-at.txt exited-at.txt exit.txt cleanup-exit.txt engine-pid.txt wrapper-pid.txt \
    campaign.log capture-exit.txt capture.stdout capture.stderr stock-retained seed-boot.log seed-bootstatus.log \
    seed-appearance.txt seed-text-size.txt invocation-input-verification.txt seed-shutdown.log seed-delete.log \
    remaining-owned-device.json launch-owner; do
    test ! -e "$run/$output"
    test ! -L "$run/$output"
done
if [[ $# == 2 ]]; then exit 0; fi

test "$0" = "$run/launch.sh"
cmp "$run/launch.sh" "$scope/launch.sh"
mkdir -m 700 "$run/launch-owner"

engine_pid=
capture_pid=
cleanup() {
    local original_exit=$? cleanup_exit=0
    if [[ -n "$engine_pid" ]] && kill -0 "$engine_pid" 2>/dev/null; then
        wait "$engine_pid" || true
    fi
    if [[ -n "$capture_pid" ]] && kill -0 "$capture_pid" 2>/dev/null; then
        wait "$capture_pid" || true
    fi
    xcrun simctl shutdown "$seed" > "$run/seed-shutdown.log" 2>&1 || true
    xcrun simctl delete "$seed" > "$run/seed-delete.log" 2>&1 || cleanup_exit=1
    xcrun simctl list devices -j |
        jq --arg seed "$seed" '[.devices[][] | select(.udid == $seed)]' > "$run/remaining-owned-device.json" || cleanup_exit=1
    jq -e 'length == 0' "$run/remaining-owned-device.json" > /dev/null || cleanup_exit=1
    printf '%s\n' "$cleanup_exit" > "$run/cleanup-exit.txt"
    if (( original_exit == 0 && cleanup_exit != 0 )); then exit 1; fi
}
trap cleanup EXIT
printf '%s\n' "$$" > "$run/launch-owner/pid.txt"

xcrun simctl boot "$seed" > "$run/seed-boot.log" 2>&1
xcrun simctl bootstatus "$seed" -b > "$run/seed-bootstatus.log" 2>&1
xcrun simctl ui "$seed" appearance light
xcrun simctl ui "$seed" content_size large
xcrun simctl ui "$seed" appearance > "$run/seed-appearance.txt"
xcrun simctl ui "$seed" content_size > "$run/seed-text-size.txt"
test "$(cat "$run/seed-appearance.txt")" = light
test "$(cat "$run/seed-text-size.txt")" = large
(cd "$run" && shasum -a 256 -c launch-inputs.sha256) > "$run/invocation-input-verification.txt"

date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/started-at.txt"
printf '%s\n' "$$" > "$run/wrapper-pid.txt"
"$kit" run --project-root "$run/Navigation" --config "$run/mutantkit.yml" --plan "$run/plan.json" \
    --output "$run/results.json" --no-resume --require-healthy-host > "$run/campaign.log" 2>&1 &
engine_pid=$!
printf '%s\n' "$engine_pid" > "$run/engine-pid.txt"
python3 -B "$scope/capture.py" --run "$run" --mutantkit "$kit" --repository "$repository" \
    > "$run/capture.stdout" 2> "$run/capture.stderr" &
capture_pid=$!
code=0
wait "$engine_pid" || code=$?
printf '%s\n' "$code" > "$run/exit.txt"
capture_code=0
wait "$capture_pid" || capture_code=$?
printf '%s\n' "$capture_code" > "$run/capture-exit.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/exited-at.txt"
if (( code == 0 && capture_code != 0 )); then exit 1; fi
exit "$code"
