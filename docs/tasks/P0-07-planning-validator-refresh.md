# P0-07 frozen planning validator refresh

The lead owns this component. Baseline `429deb0`. Run the current
planning validator suite and the entire 170-point Python AST inventory
against one frozen Git tree. Use the existing planning validator plan
and native filesystem fixture isolation. Retain every mutant and
classify an incomplete test receipt, timeout or infrastructure result
without awarding a kill. Preserve survivors.
[Existing validator component](P0-07-validator-current.md) ·
[Campaign repairs](P0-05-planning-validator-campaign-repair.md)

Record the exact source, test helper, canonical Markdown, backlog,
status and baseline parity inputs. Preserve the original file inventory
for the validator's link-existence checks. An independent code reviewer
and a separate tester must reconcile the exact frozen revision,
candidate inventory, result classifications and input hashes.

The scope tests planning structure and traceability. Its result belongs
to the frozen snapshot. Changed inputs require a fresh campaign before
admission to the complete P0 gate.
