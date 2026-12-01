# JOSE 6.2.18 package-tree provenance

On November 30, 2026, the implementer fetched the public MIT-licensed npm
archive from `https://registry.npmjs.org/jose/-/jose-6.2.18.tgz` with a clean
process environment and no supplied credentials. The retained archive is
[jose-6.2.18.tgz](jose-6.2.18.tgz), 50,400 bytes, SHA-256
`74f10b4021f84c0f926bcdd9fac19baf37bb6e555692fd8a106abade3ba39204`.
Its actual SHA-512 in npm Subresource Integrity form is
`sha512-doV4thUwgkrycJH4yLeqwTGIIZphHl+pk7CPReuMIhYhncmgzdko85MaCG4YQFTxqMFr1/oEH32tZuKKovcDEg==`,
matching the previously committed `backend/deno.lock` (SHA-256
`8d1805f71c09e87e612eee1b585055773e765a0bc5ee861bb892964bafcac92e`).

The archive contains 80 regular package files. Each file's relative name and
SHA-256 matched the task-specific Deno cache. The canonical tree digest is
`ef9938dfaf7909e3ea0f7477c66e8aced6cb00e3a187fc93ac42453b37fc1013`.
To calculate it, sort the relative POSIX file paths, then feed each UTF-8 path,
a NUL byte, and the binary SHA-256 of that file into one SHA-256 stream.
This comparison was performed by the implementation agent; an independent
reviewer/tester must verify it separately. It establishes byte identity with
the locked artifact, not the security of the package or its publisher.

Reproduce without network or filesystem writes, from the repository root:

```sh
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)(deny file-write*)' \
  /usr/bin/python3 -I -B evidence/P1-06-foundation-check-entrypoint/verify_jose_archive.py
```

The [verifier](verify_jose_archive.py) accepts `--cache` for another prepopulated
`jose/6.2.18` directory, checks archive member safety and uniqueness, compares
all file hashes, and recomputes the tree digest. Its recorded output is
[jose-provenance-output.txt](jose-provenance-output.txt). It does not fetch or
modify anything. The public package's MIT license is also retained in
[backend/licenses](../../backend/licenses/jose-6.2.18-MIT.txt).
