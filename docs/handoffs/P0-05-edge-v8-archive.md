# P0-05 Edge V8 archive correspondence

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `e0f88e31baccc59fce93890f9d777e145cb7d3ac`.
The documented replay reproduced the report byte for byte. A separate ELF
and archive reader checked all 4,779 matched code ranges and file offsets.
Five representative symbols matched Xcode's output. Observed duplicate
names and relocation-bearing code were excluded. Both changed-input
controls failed their digest checks, and a synthetic nonidentity address
mapping confirmed the reported file offset calculation.
[Independent review](../../evidence/P0-05-edge-v8-archive/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-v8-archive/independent-test.json)

The published Rusty V8 ARM64 archive contains 1,811 objects. For 4,779
unique function names, bytes in 547 of those objects match the locked Edge
executable at 4,687 distinct linked addresses. The comparator accounts for
all 61,774 common function names. Both opening verdicts required explicit
linked file offsets. The correction added those offsets and preserved
every previous match.
[Release and mirror evidence](../../evidence/P0-05-edge-v8-archive/README.md)
· [Full report](../../evidence/P0-05-edge-v8-archive/matches.json.gz)
· [Initial review](../../evidence/P0-05-edge-v8-archive/initial-review.json)
· [Initial independent test](../../evidence/P0-05-edge-v8-archive/initial-independent-test.json)

The positive functions include V8, ICU, libc++, libc++abi and Abseil
symbol families. The complete link map, manual publisher build invocation,
full corresponding sources, native license notices and publisher signatures
remain open. The next eligible component checks notices for the source
revisions associated with those witnessed families. There is no app or
persistence migration.
