# P0-05 bundled Supabase image license inventory

The lead owns this component. The baseline is `f01fe07`. Use separate
independent code review and testing on the same final revision. Check the
[inventory lock](../../config/toolchain.P0-image-license-inventory.json)
against the [pinned image records](../../config/toolchain.P0-supabase-images.json).

Export the locked Linux arm64 images from the task-local Docker socket. Verify
the archive's platform manifest and config bytes against the registry digests.
Check the official attached provenance statement subject for each image and
record the predicate type. The exact statement bytes identify the attachment
record; signature and publisher identity are separate properties.

Use the pinned Syft tool on the local Docker archives with update checks
disabled and no enrichment requested. Produce Syft JSON and SPDX reports.
Compare Alpine and Debian package names and versions with the images' actual
package manager records. Keep every scanner package and its license evidence,
including unknowns. Inspect runtime files outside package-manager coverage,
including the Edge executable and ONNX library. Report what the source
license and OCI attachment do and do not establish.

Tie the ONNX library to the official NuGet package using the package name,
version, archive digest and published SHA-512 response metadata. Require a
byte-identical Linux arm64 library and record the license and third-party
notice digests from that archive. Keep the remaining native and static
dependency attribution separate from the ONNX artifact match.

Retain artifact digests, counts and normalized inventory rows. Full raw
scanner reports stay in scratch with actual paths and digests. No scanners
or images are added to product code, deployment or P1 integration. Missing
license attribution stays open rather than being inferred from other packages.

## Scanner invocation

After verifying the local tool archive and binary, use an owned empty Syft
configuration. For each exported archive, run the pinned executable with the
variables below set to absolute task-owned paths.

```sh
SYFT_CHECK_FOR_APP_UPDATE=false "$p0_syft" --config "$p0_syft_config" \
  scan "docker-archive:$p0_archive" --platform linux/arm64 --scope squashed \
  -o "syft-json=$p0_output.syft.json" -o "spdx-json=$p0_output.spdx.json"
```

Use the selected manifest and config digests inside the Docker archive to
bind image identity. Docker and scanner report identifiers can describe
their local representations. Keep those fields with their original names.
