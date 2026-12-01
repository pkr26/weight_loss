#!/bin/bash
set -euo pipefail
umask 077

run=$1
repository=$(cat "$run/repository.txt")
revision=$(cat "$run/revision.txt")
seed=$(cat "$run/seed-device.txt")
mutantkit="$HOME/Library/Caches/weight-loss-dev-tools/mutantkit/1.3.2/unpacked/mutantkit-macos-arm64/mutantkit"
expected_tree=$(cat "$run/source-tree.txt")
test -n "$expected_tree"
test "$(git -C "$repository" rev-parse "${revision}:Prototypes/Navigation")" = "$expected_tree"
test "$(git -C "$repository" rev-parse HEAD:Prototypes/Navigation)" = "$expected_tree"
test "$(shasum -a 256 "$mutantkit" | cut -d ' ' -f 1)" = "$(cat "$run/tool-sha256.txt")"
xcodebuild -version | cmp -s - "$run/xcode-version.txt"
shasum -a 256 -c "$run/input-sha256.txt" > "$run/input-verification.txt"
git -C "$repository" show "${revision}:config/mutation-plan.P0-native.yml" |
    sed "s/__P0_SIMULATOR_UDID__/$seed/" |
    cmp -s - "$run/mutantkit.yml"
plan_id=$(jq -er '.planID' "$run/plan.json")
"$mutantkit" verify --project-root "$run/Navigation" --config "$run/mutantkit.yml"     --plan "$run/plan.json" --json > "$run/pre-run-verification.json"
jq -e --arg plan_id "$plan_id" '.valid and .compatibility == "match" and .planID == $plan_id'     "$run/pre-run-verification.json" > "$run/pre-run-verification-check.txt"
xcrun simctl list devices -j |
    jq -e '[.devices[][] | select(.name | startswith("mutantkit-clone-"))] | select(length == 0)'     > "$run/pre-run-clones.json"
xcrun simctl list devices -j |
    jq -e --arg seed "$seed" '.devices["com.apple.CoreSimulator.SimRuntime.iOS-27-2"][] |
    select(.udid == $seed and .name == "Weight Loss P0 native mutation seed" and .isAvailable)'     > "$run/owned-seed-before.json"
test ! -e "$run/results.json"
test ! -e "$run/campaign.log"

cleanup_seed() {
    local original_exit=$? cleanup_exit=0
    xcrun simctl shutdown "$seed" > "$run/seed-shutdown.log" 2>&1 || true
    xcrun simctl delete "$seed" > "$run/seed-delete.log" 2>&1 || cleanup_exit=1
    xcrun simctl list devices -j | jq --arg seed "$seed"         '[.devices[][] | select(.udid == $seed or (.name | startswith("mutantkit-clone-")))]'         > "$run/remaining-seed-or-clones.json" || cleanup_exit=1
    jq -e 'length == 0' "$run/remaining-seed-or-clones.json" > /dev/null || cleanup_exit=1
    printf '%s\n' "$cleanup_exit" > "$run/cleanup-exit.txt"
    if (( original_exit == 0 && cleanup_exit != 0 )); then exit 1; fi
}
trap cleanup_seed EXIT

xcrun simctl bootstatus "$seed" -b > "$run/seed-boot.log" 2>&1
xcrun simctl ui "$seed" appearance light
xcrun simctl ui "$seed" content_size large
xcrun simctl ui "$seed" appearance > "$run/seed-appearance.txt"
xcrun simctl ui "$seed" content_size > "$run/seed-text-size.txt"
test "$(cat "$run/seed-appearance.txt")" = light
test "$(cat "$run/seed-text-size.txt")" = large
# Boot and Settings changes can briefly raise host load after the seed reports ready.
cores=$(sysctl -n hw.activecpu)
ready_samples=0
while (( ready_samples < 4 )); do
    load=$(sysctl -n vm.loadavg | awk '{print $2}')
    other_active=$(xcrun simctl list devices -j |
        jq -er --arg seed "$seed" '[.devices[][] |
            select(.udid != $seed and (.state == "Booted" or .state == "Booting"))] | length')
    printf '%s load1=%s cores=%s other_active_simulators=%s\n' \
        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$load" "$cores" "$other_active" \
        >> "$run/settling-samples.txt"
    if [[ "$other_active" = 0 ]] &&
        awk -v load="$load" -v cores="$cores" 'BEGIN { exit (load > 1.5 * cores) }'; then
        ready_samples=$((ready_samples + 1))
    else
        ready_samples=0
    fi
    if (( ready_samples < 4 )); then sleep 20; fi
done
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/started-at.txt"
printf '%s\n' "$$" > "$run/wrapper-pid.txt"
printf 'Frozen revision %s, plan %s. Campaign log %s/campaign.log\n' "$revision" "$plan_id" "$run"
engine_exit=0
verified_source=$(mktemp -d "$run/verified-source.XXXXXXXX")
tar -xf "$run/native-source.tar" -C "$verified_source"
find "$run/Navigation" -type l -print > "$run/frozen-source-symlinks.txt"
test ! -s "$run/frozen-source-symlinks.txt"
diff -rq "$verified_source" "$run/Navigation" > "$run/full-source-verification.txt"
xcrun simctl list devices -j |
    jq -e '[.devices[][] | select(.name | startswith("mutantkit-clone-"))] | select(length == 0)' \
    > "$run/invocation-clones.json"
"$mutantkit" run --project-root "$run/Navigation" --config "$run/mutantkit.yml" \
    --plan "$run/plan.json" --output "$run/results.json" --no-resume --require-healthy-host \
    > "$run/campaign.log" 2>&1 || engine_exit=$?
printf '%s\n' "$engine_exit" > "$run/exit.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/exited-at.txt"
exit "$engine_exit"
