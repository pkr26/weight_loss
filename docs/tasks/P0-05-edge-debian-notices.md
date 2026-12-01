# P0-05 Edge image Debian notices

Reconcile the Edge image's 15 installed Debian package rows with declared
license `NOASSERTION` against the image's own package notices. The image
root entry in the SPDX document has a separate scope. The saved archive
must match the locked Linux ARM64 image.
[Image lock](../../config/toolchain.P0-supabase-images.json)
· [Prior inventory](../handoffs/P0-05-supabase-image-license-inventory.md)

Verify the selected manifest, config and six layers. Read the final
filesystem's `/var/lib/dpkg/status`, copyright files, document aliases and
common licenses from the verified layer data. Account for relevant
whiteouts. Match the 15 selected SPDX rows to installed package names and
exact versions. Resolve package aliases within the image's document tree
and check that each target has the same source and source version and is
listed as a dependency. Hash the resolved regular files. For common license
references, retain the original reference and the resolved file digest.
[Debian copyright policy](https://www.debian.org/doc/debian-policy/ch-docs.html#copyright-information)

Use the raw legacy documents as evidence of their particular statements.
Record inclusive, one-based line spans. Hash the selected UTF-8 lines
joined with LF and without an added terminal LF. Keep the complete notice
hash separately. Avoid deriving a license for
the whole binary package from a shared license filename or a source notice
that combines several components. Debian's machine-readable format is
optional. Leave the original SPDX declarations in place.
[Debian copyright format](https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/)

Separate independent review and testing must reproduce this evidence on
the same final revision. Use read-only archive inspection and synthetic
scratch outputs. Edge runtime libraries that fall outside Debian package
ownership, the full image license gate and publishing signatures remain
open.
