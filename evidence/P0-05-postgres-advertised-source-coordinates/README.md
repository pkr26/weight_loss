# PostgreSQL advertised source coordinates

The replay combined 5,924 previously verified recipes with 40
authenticated advertised recipes. Each of the 41 selected image store
paths belongs to an active owner whose original registry has an empty
derivation field. The report preserves the registered state and the
separate candidate recipe identity for every owner.
[Candidate coordinates](verification.json)
· [Authenticated recipes](../P0-05-postgres-advertised-recipe-bytes/README.md)

The 41 candidate recipe associations declare 39 distinct source paths.
Their direct graphs are missing 126 distinct recipes. Nine associations
have a fixed-source candidate observed through an available direct
dependency, with uninspected siblings retained. All 41 owner source
graphs remain unresolved. The original copy layer lacks all 39 declared
source paths.

Replay using the original digest-locked PostgreSQL image archive and the
retained recipe receipts. The verifier does all work offline. Its report
SHA-256 is
`39b353b36df4e7502284d19ef2c79dccdf5679457018efc609e7615fdd7fc26e`.
[Locked image evidence](../P0-05-postgres-nix-closure/README.md)

```sh
python3 -I -B -S evidence/P0-05-postgres-advertised-source-coordinates/verify.py \
  --image /path/to/postgres.tar
```

The output declarations are input-addressed. The source coordinates
describe candidate recipes. Build attribution and license notices
require separate evidence.
