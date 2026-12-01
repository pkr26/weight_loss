# P0-05 Edge compiler runtime relocation values

Independent code review and independent testing passed on exact
revision `d6d49ddbeaacaf8af8a0d300c4639a1a57017017`. The offline
replay reproduced the report byte for byte. Independent decoding
confirmed all 14 relocation words, five address pairs, four calls
and 11 loader tags. All 48 independent controls passed.
[Independent review](../../evidence/P0-05-edge-relocation-values/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-relocation-values/independent-test.json)

The four data-object pairs reach two writable BSS symbols. The
remaining pair reaches the matching eight archive literal bytes.
Three calls reach the same PLT/GOT slot for `getauxval@GLIBC_2.17`.
The last reaches the local CPU-feature constructor. The version
lookup checks the actual loader record at index 2 and its ELF hash
`0x06969197`.
[Evidence and replay](../../evidence/P0-05-edge-relocation-values/README.md)

The earlier cases exposed loader table, memory-mapping, register
and version-hash gaps. The repaired code rejects those controls.
The runtime-selected address, historical build root and invocation,
complete image attribution, delivered notices and publisher
signatures remain open.
[Initial review](../../evidence/P0-05-edge-relocation-values/initial-review.json)
· [Initial test](../../evidence/P0-05-edge-relocation-values/initial-test.json)
· [Second review](../../evidence/P0-05-edge-relocation-values/second-review.json)
· [Second test](../../evidence/P0-05-edge-relocation-values/second-test.json)
