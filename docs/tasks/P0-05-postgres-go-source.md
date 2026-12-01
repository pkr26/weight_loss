# P0-05 PostgreSQL gosu module source attribution

The lead owns this component. Baseline `725242a`. Bind the Linux ARM64
gosu executable from the exact PostgreSQL image to the embedded Go build
information and the three scanner rows without license metadata. Verify
the original image layer digest and its uncompressed OCI DiffID. Use the
published, checksum-verified Go tool to read the binary as data.
[Image evidence](../handoffs/P0-05-supabase-image-license-inventory.md)
· [Go build information](https://pkg.go.dev/debug/buildinfo)

Check the exact Go proxy source archives and go.mod checksums against
the pinned Go checksum database observations. Compare both dependency
module checksums to the binary and the original gosu go.sum. Compare the
main module pseudo-version and reported VCS revision and time. Preserve
the source license and patent text and the scanner's original declarations.
No executable from the image runs. A source match supplies attribution
for these modules. Reproducible building, publisher authentication and
complete bundled attribution remain separate.
[Go module authentication](https://go.dev/ref/mod#authenticating)

Obtain separate code review and testing on the same revision. Cover the
exact image, layer, metadata, original scanner rows, module and license
digests, and malformed or mismatched inputs.
