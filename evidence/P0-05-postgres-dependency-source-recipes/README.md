# PostgreSQL dependency source recipes

Use `python3 -B verify.py --image /path/to/postgres.tar --responses downloads.json`
to replay the exact local image, prior source survey, signed fingerprints and
retained recipe responses. Use `--download` with a fresh path to acquire the
four exact cache recipe objects and keep a separate transport receipt.

Exit `0` requires all four recipes and fixed output bindings. Exit `2`
reports incomplete recipe verification and preserves each result. Exit `1`
reports invalid evidence or verification setup. The trusted cache signatures
cover the store path, NAR hash, NAR size and references. The output report
stores published deriver hints separately. The source files or trees are
outside this download scope.
[Report](verification.json) · [Raw recipe responses](downloads.json) ·
[Task acceptance](../../docs/tasks/P0-05-postgres-dependency-source-recipes.md)
