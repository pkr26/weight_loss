# Superseded native mutation campaign

This run used study revision `11be06f5d8a930be9c55e4db9ec7d9b8d6b43c62`
and MutantKit plan `plan_6af2495eab79818e`. Its clean baseline passed
26 of 26. The runner used one simulator lane because the resolved config
set a test batch size. A new End hit target and the changed test suite
superseded this source.
[Plan](plan.json) · [Configuration](mutantkit.yml)

The lead sent SIGINT to the owned runner to preserve completed outcomes.
After the runner continued processing its prepared batches, the lead sent
a second SIGINT. The runner exited with code 7 and emitted 26 of 66
candidate outcomes. It classified 25 as assertion kills and one as
`noCoverage` (`mut_c5c930a571a8a25e`). Forty candidates have no outcome.
The interrupted attempt has no score and contributes zero outcomes to
qualification of the current source.
[First signal](interrupted-at.txt) · [Second signal](canceled-at.txt)
· [Terminal report](terminal-report.json) · [Runner log](campaign.log)

The archive retains all 26 observation receipts and their manifest.
The matching source archive SHA-256 is
`93b637b6ac980faca5ddfcf3095ce8cf11df89d501f1bd7df9c32c700073fc71`.
The terminal checkpoint remains in the original task cache with SHA-256
`5c1d58c3860250a20f550080feb5b544ad7c5ff57ac6e82629940c3c5b69011a`.
The earlier full-suite receipt fallback applies to the earlier source.
[Manifest](manifest.json) · [Run manifest](run-manifest.json)
· [Receipt fallback](../../docs/handoffs/P0-05-native-receipt-fallback.md)
