# P0-05 bundled Supabase image license inventory

Independent code reviewer `/root/execution_review` and independent tester
`/root/native_audit` gave green verdicts on
`e44489416f44ef08af5c259a24ebb792312b5fa0`. The pinned Syft release, its
binary and license matched their source records. Two independent scans
reproduced the package inventories on the exact ARM64 image contents.
Both OCI attachment statements bind their image manifests and use the
SLSA provenance predicate. Publisher signatures remain unverified.
[Inventory lock](../../config/toolchain.P0-image-license-inventory.json)
[Independent results](../../evidence/P0-05-supabase-image-license-inventory/independent-test.json)
[Public artifact discovery](P0-05-oci-signature-discovery.md)

PostgreSQL has 326 scanner entries. All 40 Alpine installed package names
and versions matched. The inventory retains 284 rows without scanner
license metadata, including 274 Nix rows, seven binaries and three Go
modules. Alpine declarations and scanner tokens are recorded separately.
The Edge scanner found all 101 installed Debian packages and attached
license metadata to each. Its SPDX documents still report 15 declared
licenses as NOASSERTION. The Edge executable, debug file and ONNX
libraries are outside Debian package ownership.
[PostgreSQL rows](../../evidence/P0-05-supabase-image-license-inventory/postgres-package-licenses.json)
[Edge rows](../../evidence/P0-05-supabase-image-license-inventory/edge-runtime-package-licenses.json)

The gosu follow-up binds the three Go module rows to their source license
and patent files. The separate Nix notice evidence preserves 13 exact
in-image files. The generic ELF follow-up binds seven scanner rows to
eight registered Nix owners and retains each original declaration.
[Go source evidence](P0-05-postgres-go-source.md)
· [Nix notice evidence](P0-05-postgres-shipped-notices.md)
· [Generic ELF ownership](P0-05-postgres-binary-ownership.md)

The official NuGet package's published checksum matches its downloaded
bytes. Its ARM64 ONNX library was byte-identical to all three paths
inside the Edge image. The MIT license and third-party notice digests
match the recorded package. The remaining PostgreSQL and Edge dependency
license gaps require separate evidence. The 247 Python tests, 19 contract
fixtures and 14 policy-review tests passed. No product code or deployment
changed.
[ONNX correspondence](../../evidence/P0-05-supabase-image-license-inventory/onnxruntime-provenance.json)
