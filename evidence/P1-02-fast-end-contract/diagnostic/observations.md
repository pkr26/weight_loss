# Pre-fix cross-runtime diagnostic

2026-11-29; independent tester `/root/tester`. Tested ProductCore source with
FastEndCommand.swift SHA-256 `25fbdc56a532a950f73856bec28210a806859121d11edac9c49d542a8aff6c7c` and Identifiers.swift
`a637d8fb35097a642b91bec3c3563090ee7e363121d1cd016d4c72fbc326bfec`.
This revision failed the independent raw-input parity check and is not green.

For 141 raw JSON cases, Swift `FastEndCommand.decodeJSON` and Python's ordinary
`json.loads` plus the existing object validator agreed on all 129 nonduplicate
cases, including 1.0, exponent notation, integer overflow, wrong fields, IDs,
timestamps, reasons and genuine fixtures. A separate generic/spoofed decoder
entry bypass check passed. They disagreed on all 12 deliberately duplicate-key
cases: Foundation's parser selected the first occurrence in these samples;
Python's ordinary parser selected the last. For example, schema_version `1`
then `1.0` was accepted by Swift but rejected by the Python object validator;
the reversed input was rejected by Swift and accepted by Python. Similar
mismatches occurred for revision, duplicate precondition objects, payload end
reason and device ID, each in both orders. These are differences in parsing raw
bytes before object validation; JSON Schema objects do not preserve duplicates.

All exact synthetic inputs, manifest, generator, test and per-case parser results
are retained here. This diagnostic does not assert that a deployed service
exists or determine which parser's duplicate behavior is inherently correct.
A coordinated strict raw-JSON duplicate rejection profile is under development.
