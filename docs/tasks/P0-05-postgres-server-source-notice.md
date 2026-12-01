# P0-05 PostgreSQL 17.6 source notice

The lead owns this component. Baseline `dd7f3af`. Tie the exact active
PostgreSQL Nix output to the package derivation in the locked image and
the fixed-output source derivation it references. Verify the source
archive against the recipe's flat SHA-256 and the published release
checksum. Retain the exact source copyright and legal documentation.
[Registered ELF owner](../handoffs/P0-05-postgres-binary-ownership.md)
· [Official release](https://www.postgresql.org/ftp/source/v17.6/)

Record the seven ordered patches and the separate postPatch action.
Six patch files and the locale patch template are present in the
image. Verify the generated locale recipe by reading its content and
applying the recorded literal substitution as data. Preserve the
distinction between stored and reconstructed bytes. Check the patch
targets and keep separate evidence requirements for linked build
reproducibility, other dependencies and distribution notices.

Obtain separate independent code review and testing on the same
revision. Test the real image and release source, mismatched notice and
archive, altered recipe/patch inputs and unsafe tar paths. The replay
reads data and performs neither package execution nor shell evaluation.
