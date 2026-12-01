# P0-06 OS delivery of study links

The synthetic study target receives `prototype-nav` URLs from iOS. A cold
History link waits for the explicit layout choice. A warm History link asks
how to handle an open draft. Cancel restores the draft and keyboard and Save
opens History in Me while retaining the draft for this study session. Invalid
parameters and record-ID paths show a refusal. A hidden typed Meds link still
opens Settings with the tab absent. [Independent simulator test](../../evidence/P0-06-os-link-delivery/independent-test.txt) · [Code review](../../evidence/P0-06-os-link-delivery/independent-review.json)

All four selected cases passed with zero failures on iPhone 17e, iOS Simulator
27.2. The current implementation leaves the archived Foundation parser bytes
unchanged. URL registration belongs to the isolated synthetic target. The app
holds the most recent launch URL for the chooser in memory. No durable storage
or product route migration is required. This adds evidence for P0-NAV-08 and
P0-NAV-09. Minimum iOS, real-account lifecycle and full protocol evidence remain
pending under their respective packages.
