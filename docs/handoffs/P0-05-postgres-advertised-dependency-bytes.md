# P0-05 PostgreSQL advertised direct recipe dependency bytes

Independent code review and testing approved
`db1cc241f4cc0812befe245d6bfb94176810c826`. Both reproduced the report
byte for byte from plain and gzip receipts. The tester independently
checked all 126 recipe objects and passed 55 focused controls and 630
signature mutation checks.
[Independent review](../../evidence/P0-05-postgres-advertised-dependency-bytes/independent-review.json)
· [Independent test](../../evidence/P0-05-postgres-advertised-dependency-bytes/independent-test.json)

All 126 authenticated recipes match the compressed objects, signed
NARs, Nix text store paths and complete input references. The report
preserves 1,157 signed references, 243 candidate owner associations
and all 126 Supabase lookup misses. Source declaration reconciliation
and notice attribution remain open.
[Verification report and replay](../../evidence/P0-05-postgres-advertised-dependency-bytes/README.md)
