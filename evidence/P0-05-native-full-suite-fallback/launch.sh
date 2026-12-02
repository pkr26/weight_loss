#!/bin/bash
set -euo pipefail
set -o noclobber
umask 077

if [[ $# != 1 && ! ( $# == 2 && $2 == --check ) ]]; then
    printf '%s\n' 'Use launch.sh CAMPAIGN [--check].' >&2
    exit 2
fi
run=$1
repository=$(cat "$run/repository.txt")
scope="$repository/evidence/P0-05-native-full-suite-fallback"
mutantkit="$HOME/Library/Caches/weight-loss-dev-tools/mutantkit/1.3.2/unpacked/mutantkit-macos-arm64/mutantkit"
runtime_sha=b0dde220bd7d720e48a2a71c73fbe1aca8a533833e61b88db9436c47004cfaa5
test "$(shasum -a 256 "$scope/runtime.py" | cut -d ' ' -f 1)" = "$runtime_sha"
seed=$(jq -er .seed "$run/selection.json")
check=(python3 -B "$scope/runtime.py" --run "$run" --mutantkit "$mutantkit" --check-repository "$repository")
if [[ $# == 2 ]]; then
    "${check[@]}"
    exit 0
fi

test "$0" = "$run/launch.sh"
cmp -s "$run/launch.sh" "$scope/launch.sh"
preflight=$(mktemp "$run/preflight.XXXXXXXX")
"${check[@]}" >| "$preflight"
ln "$preflight" "$run/owned-launch-preflight.json"
test "$seed" = "$(jq -er .seed.udid "$run/owned-launch-preflight.json")"
cat "$scope/runtime.py" > "$run/runtime.py"
test "$(shasum -a 256 "$run/runtime.py" | cut -d ' ' -f 1)" = "$runtime_sha"
ln "$run/fallback-plan.json" "$run/plan.json"
jq -er '.declared_debug_tests[]' "$run/selection.json" > "$run/declared-debug-tests.txt"
shasum -a 256 "$run/"{native-source.tar,mutantkit.yml,plan.json,full-plan.json,selection.json,declared-debug-tests.txt,runtime.json} \
    > "$run/input-sha256.txt"
verified_source=$(mktemp -d "$run/verified-source.XXXXXXXX")
tar -xf "$run/native-source.tar" -C "$verified_source"

engine_pid=
cleanup_seed() {
    local original_exit=$? cleanup_exit=0
    if [[ -n "$engine_pid" ]] && kill -0 "$engine_pid" 2>/dev/null; then
        wait "$engine_pid" || true
    fi
    xcrun simctl shutdown "$seed" > "$run/seed-shutdown.log" 2>&1 || true
    xcrun simctl delete "$seed" > "$run/seed-delete.log" 2>&1 || cleanup_exit=1
    xcrun simctl list devices -j | jq --arg seed "$seed" \
        '[.devices[][] | select(.udid == $seed or (.name | startswith("mutantkit-clone-")))]' \
        > "$run/remaining-seed-or-clones.json" || cleanup_exit=1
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

cores=$(sysctl -n hw.activecpu)
ready_samples=0
exec 3> "$run/settling-samples.txt"
while (( ready_samples < 4 )); do
    load=$(sysctl -n vm.loadavg | awk '{print $2}')
    other_active=$(xcrun simctl list devices -j |
        jq -er --arg seed "$seed" '[.devices[][] |
            select(.udid != $seed and (.state == "Booted" or .state == "Booting"))] | length')
    printf '%s load1=%s cores=%s other_active_simulators=%s\n' \
        "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" "$load" "$cores" "$other_active" >&3
    if [[ "$other_active" = 0 ]] && awk -v load="$load" -v cores="$cores" 'BEGIN { exit (load > 1.5 * cores) }'; then
        ready_samples=$((ready_samples + 1))
    else
        ready_samples=0
    fi
    if (( ready_samples < 4 )); then sleep 20; fi
done
exec 3>&-

shasum -a 256 -c "$run/input-sha256.txt" > "$run/input-verification.txt"
find "$run/Navigation" -type l -print > "$run/frozen-source-symlinks.txt"
test ! -s "$run/frozen-source-symlinks.txt"
diff -rq "$verified_source" "$run/Navigation" > "$run/full-source-verification.txt"
xcrun simctl list devices -j |
    jq -e '[.devices[][] | select(.name | startswith("mutantkit-clone-"))] | select(length == 0)' > "$run/invocation-clones.json"
test "$(shasum -a 256 "$run/runtime.py" | cut -d ' ' -f 1)" = "$runtime_sha"
python3 -B "$run/runtime.py" --evidence "$repository/evidence" --run "$run" --mutantkit "$mutantkit" \
    --ready-repository "$repository" > "$run/launch-ready.json"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/started-at.txt"
printf '%s\n' "$$" > "$run/wrapper-pid.txt"
printf 'Fallback work unit %s. Campaign log %s/campaign.log\n' "$(jq -er .work_unit_id "$run/selection.json")" "$run"
"$mutantkit" run --project-root "$run/Navigation" --config "$run/mutantkit.yml" --plan "$run/plan.json" \
    --output "$run/results.json" --no-resume --require-healthy-host > "$run/campaign.log" 2>&1 &
engine_pid=$!
printf '%s\n' "$engine_pid" > "$run/engine-pid.txt"

attempt=0
capture_state=unavailable_before_teardown
while kill -0 "$engine_pid" 2>/dev/null; do
    if rg -q '^mutants \[[1-7]/8\] ' "$run/campaign.log"; then
        attempt=$((attempt + 1))
        if python3 -B "$run/runtime.py" --evidence "$repository/evidence" --run "$run" \
            --mutantkit "$mutantkit" --capture "$run/baseline-retained" \
            > "$run/baseline-capture-$attempt.json" 2> "$run/baseline-capture-$attempt.stderr"; then
            capture_state=baseline_capture_retained
            break
        fi
    fi
    sleep 10
done
engine_exit=0
wait "$engine_pid" || engine_exit=$?
printf '%s\n' "$engine_exit" > "$run/exit.txt"
date -u '+%Y-%m-%dT%H:%M:%SZ' > "$run/exited-at.txt"
jq -n --arg state "$capture_state" --argjson attempts "$attempt" --argjson engine_exit "$engine_exit" \
    '{state: $state, attempts: $attempts, engine_exit: $engine_exit}' > "$run/baseline-capture-status.json"
if (( engine_exit == 0 )) && [[ "$capture_state" != baseline_capture_retained ]]; then
    exit 3
fi
exit "$engine_exit"
