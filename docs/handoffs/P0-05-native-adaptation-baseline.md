# P0-05 native adaptation baseline

The first pooled campaign stopped at 25/26 clean tests with zero mutation
observations. Its sandbox was removed by the runner. A standalone replay
on the same source reproduced the adaptation failure and retained its
hierarchy. The Shift button overlapped the scroll viewport by about a point.
The tap left the preview current, and the subsequent Accept succeeded.
[Failed campaign](../../evidence/P0-05-native-adaptation-baseline/failed-campaign.json)
· [Replay geometry](../../evidence/P0-05-native-adaptation-baseline/replay-before-fix-hierarchy.txt)

The adapted test reveals Shift and Accept inside the viewport and checks
the stale state before attempting acceptance. Independent review by
`/root/execution_review` and testing by `/root/native_audit` were green on
`e1a16d309b566c7cddab6f20863dfe3d03369ffd`. The tester ran all 26 declared
tests on a fresh iPhone 17e simulator, iOS 27.2 (24B8117), Debug with
coverage. All passed. There were zero failures, skips or runtime warnings.
[Review](../../evidence/P0-05-native-adaptation-baseline/independent-review.json)
· [Independent test](../../evidence/P0-05-native-adaptation-baseline/independent-test.json)
· [Complete summary](../../evidence/P0-05-native-adaptation-baseline/full-summary.json)

The lead also passed both adaptation tests on a separate simulator. The
fresh native mutation campaign restarted from the same reviewed source with
all 66 application points and no resumed outcomes. The standalone baseline
and the complete mutation campaign have separate results.
[Lead replay](../../evidence/P0-05-native-adaptation-baseline/replay-after-fix.json)
· [Restart hashes](../../evidence/P0-05-native-adaptation-baseline/restarted-campaign-hashes.txt)
