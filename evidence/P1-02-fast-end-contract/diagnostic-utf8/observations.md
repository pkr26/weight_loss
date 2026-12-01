# Invalid UTF-8 diagnostic

2026-11-29; independent tester `/root/tester`. A synthetic JSON byte sequence
contains `SECRET_CANARY` and an invalid UTF-8 byte. Decoding the bytes before
calling the string-typed Python helper raises `UnicodeDecodeError`. Its normal
string is generic, but `repr(error)` retains the original bytes and thus the
synthetic canary. The contract-validation CLI catches this error and prints a
generic failure; this does not prove every future caller safely handles it.

This is an ingress/error-handling boundary issue, not evidence of a running
service. The diagnostic input and check are preserved here. Swift's strict
entry point rejected the same bytes and its tested error description, userInfo
and localizedDescription did not expose the canary. The disposition must
explicitly distinguish raw-byte ingress from the existing string helper.
