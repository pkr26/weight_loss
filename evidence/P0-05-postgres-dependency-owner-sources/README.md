# PostgreSQL dependency owner source trace

Use `python3 -B discover.py --image /path/to/postgres.tar` to observe the
two pinned public caches. Save stdout to a fresh observation file. Replay
with `--responses observations.json` and the same image. Replay reconstructs
the owner and request schedule and validates the retained response bodies
and classified rows without network access. The PostgreSQL OCI archive hash
is `0500b43fad8e9ea118e3f4ea00f3ead8f6c43bea97c62ddf8fe706139f2f1484`.

Every surveyed owner retains its empty registered deriver. The report
distinguishes declarations from cache outcomes. The selected child recipe
bytes, any published signature, and the source file or tree still require
verification for this relationship.
[Survey](observations.json) · [Replay implementation](discover.py) ·
[Task acceptance](../../docs/tasks/P0-05-postgres-dependency-owner-sources.md) ·
[Nix store path specification](https://nix.dev/manual/nix/2.32/protocols/store-path)
