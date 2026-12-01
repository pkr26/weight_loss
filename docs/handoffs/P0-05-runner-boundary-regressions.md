# P0-05 mutation runner boundary regressions

Independent code reviewer `/root/execution_review` and independent tester
`/root/native_audit` gave green verdicts on
`11b01e1e7d3973d15149661b22b3d94b94f98244`. The independent review confirmed
that dropping a discovered test changes the observed count from two to one
with no skips and two successful subprocess exits. The runner records that
mutant as infrastructure. A complete passing suite remains a survivor.

The full runner-source campaign recorded 100 of 101 behavioral kills with
no infrastructure errors, invalid results or timeouts. Three of four prior
survivors now fail at their intended assertions. The fourth changes JSON key
order in the command-line summary and remains a survivor. All 242 ordinary
tests passed. The mutation result covers only the runner source and leaves
whole-phase qualification pending.
[Raw results](../../evidence/P0-05-runner-boundary-regressions/results.json)
[Independent verification](../../evidence/P0-05-runner-boundary-regressions/independent-test.json)
