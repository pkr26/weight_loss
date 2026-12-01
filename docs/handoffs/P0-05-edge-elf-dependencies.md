# P0-05 Edge ELF dependencies

Independent review by `/root/execution_review` and independent testing by
`/root/native_audit` were green on `15e9a207699c9e8676aeba6fdf210322a517e661`.
The locked Edge executable and separate debug file share a GNU build ID.
The executable's debuglink filename and CRC32 match the complete debug
file, and both independent checks rejected changed bytes. All three
bundled ARM64 ONNX files match the earlier package receipt.
[Review](../../evidence/P0-05-edge-elf-dependencies/independent-review.json)
· [Independent test](../../evidence/P0-05-edge-elf-dependencies/independent-test.json)

The recursive declared ELF graphs contain four names for Edge and eight
for ONNX. All eight installed library files match exact Debian package
owners and versions. Two of the image's 83 cache entries name the
AArch64 loader and resolve to the same file.
[ELF and package receipts](../../evidence/P0-05-edge-elf-dependencies/closure.json)

Full license attribution still requires evidence for Rust static linkage,
runtime-loaded dependencies and the remaining image contents. OCI
publisher signature verification remains open.
