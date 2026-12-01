# P0-05 wire JSON Unicode boundary regression

The lead owns this contract-test component. The baseline is `1eab627`.
Independent review and testing must approve the same final revision.

The previous prerequisite round retained the Python AST mutation at the
UTF-16 surrogate range's upper bound. Exercise the actual JSON input with
a single escaped `U+DFFF` code unit, then accept a valid pair ending with
the same code unit and yielding Unicode scalar `U+10FFFF`. Confirm the
validator reports the expected error and never alters the accepted scalar.

Run the contract fixtures, ordinary Python tests and the complete
`scripts/validate_contracts.py` mutation group. Retain every candidate's
result and confirm the exact former survivor has a behavioral result. The
existing validator code, supported formats and contract files remain the
same. The test changes no production data, policy, schema or approval.
