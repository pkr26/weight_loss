# PostgreSQL gosu Go source evidence

The pinned ARM64 image contains one regular `usr/local/bin/gosu` in
layer 6. Both the compressed layer digest and uncompressed DiffID
match. The published Go 1.26.1 tool reads the ELF's build information
without executing it. The embedded module list contains gosu,
`github.com/moby/sys/user` and `golang.org/x/sys`.
[Verification report](verification.json)
· [Go build information reader](https://pkg.go.dev/debug/buildinfo)

The gosu main module records the clean Git revision that corresponds to
tag `1.19`, the tag named by the pinned Supabase Dockerfile. The main
checksum is absent in the ELF. Both dependency checksums match the
embedded checksums, the authenticating Go module download, the
recomputed source archive hashes and the original gosu go.sum. The
offline replay checks the pinned download receipt and full module origin
records. The scanner's original license declarations remain empty.
Linked ELF reproducibility remains open.
[Pinned Supabase recipe](https://github.com/supabase/postgres/blob/18464f5d928cc2bfb2f9d5b018894d808f5c705f/Dockerfile-17#L49-L68)
· [Go module download receipt](module-download-receipt.json)
· [Go checksum rules](https://go.dev/ref/mod#authenticating)

The exact source files include separate copies of the gosu and Moby
Apache 2.0 license. The nested Moby module carries its repository's root
license. The x/sys source has both a license and a patent grant. Complete
image attribution and release notice delivery remain open.
[gosu license](notices/gosu-LICENSE.txt)
· [Moby license](notices/moby-sys-user-LICENSE.txt)
· [x/sys license](notices/x-sys-LICENSE.txt)
· [x/sys patents](notices/x-sys-PATENTS.txt)
· [Go nested module license rules](https://go.dev/ref/mod#vcs-license)

## Replay

Use the retained PostgreSQL archive, the Go binary unpacked from the
official Darwin ARM64 `go1.26.1` tarball and the owned Go download cache.
The official Go tarball SHA-256 is
`353df43a7811ce284c8938b5f3c7df40b7bfb6f56cb165b150bc40b5e2dd541f`.
The replay itself is offline and verifies the selected tool digest.
[Official release checksum](https://go.dev/dl/#go1.26.1)
· [PostgreSQL archive evidence](../P0-05-supabase-image-license-inventory/archive-evidence.json)

To populate an empty module cache using the verified Go binary, use
the following command from a fresh scratch directory. The replay's cache
argument is that `GOMODCACHE` directory with `/cache/download` appended.

```sh
GOENV=off GOTOOLCHAIN=local GOWORK=off GOFLAGS= \
  GOPATH="$pg_go_scratch/gopath" GOMODCACHE="$pg_go_scratch/modules" \
  GOCACHE="$pg_go_scratch/go-cache" \
  GOPROXY=https://proxy.golang.org GOSUMDB=sum.golang.org \
  GOPRIVATE= GONOPROXY=none GONOSUMDB=none GOINSECURE= \
  "$pg_go_reader" mod download -json \
  github.com/tianon/gosu@v0.0.0-20250923190938-6456aaa0f3c8 \
  github.com/moby/sys/user@v0.1.0 golang.org/x/sys@v0.1.0
```

```sh
(
  set -eu
  : "${postgres_archive:?Set the locked PostgreSQL archive path}"
  : "${pg_go_reader:?Set the verified Go executable path}"
  : "${pg_go_scratch:?Set the scratch directory that holds the module cache}"
  pg_go_evidence=evidence/P0-05-postgres-go-source
  pg_go_replay=$(mktemp -d)
  python3 -I -B -S "$pg_go_evidence/verify.py" --archive "$postgres_archive" \
    --go "$pg_go_reader" --module-download-cache "$pg_go_scratch/modules/cache/download" \
    > "$pg_go_replay/verification.json"
  cmp "$pg_go_replay/verification.json" "$pg_go_evidence/verification.json"
)
```
