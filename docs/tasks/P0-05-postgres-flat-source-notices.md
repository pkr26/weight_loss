# P0-05 PostgreSQL flat-source notice evidence

The lead owns this component. Baseline `d501f26`. Attempt the 23 distinct
flat-hash upstream source archives declared by the pinned PostgreSQL
image's Nix recipes. Bind each retrieved archive to its fixed SHA-256.
Retain unavailable, changed or unrecognized artifacts and any owner with
no observed notice. Keep each source tied to its original Nix owner rows.
[Source coordinates](../handoffs/P0-05-postgres-nix-source-coordinates.md)

Collect original notice bytes from regular files at the release root and
in its direct documentation and license directories. Identify files by
their license, copying, copyright, notice or patent names.
Retain path and file digests and check the generated artifact can replay
deterministically. The scope is upstream source notice evidence for the
selected flat archives. Recursive packages, selected package patches,
transitive attribution and release distribution notices remain open.

Obtain independent code review and testing on the same revision. Exercise
real archived inputs and negative cases for changed hashes, source identity,
malformed archive entries and unavailable downloads. Treat archive members
as data throughout the process.
