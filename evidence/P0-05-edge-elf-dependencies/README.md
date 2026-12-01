# Edge image ELF evidence

The locked executable and its separate debug file have GNU build ID
`130087012f91e60c064e30560e431aa7d0d20797`. The executable names
`edge-runtime.debug` and declares CRC32 `b638de8a`. The complete debug
file produced that value. Appending a control byte changed the checksum.
[Image and ELF receipts](closure.json)

The Edge executable declares four shared-library names. The bundled ONNX
library declares eight and contains `$ORIGIN` as its runpath. Following
these declared dependencies adds no further names. All eight resolve to
unique canonical image files owned by `libc6`, `libgcc-s1` or
`libstdc++6`. The image's cache has 83 entries, including two aliases for
the AArch64 loader that resolve to the same file.
[Dependency graph and cache records](closure.json)
· [Debian notice evidence](../../docs/handoffs/P0-05-edge-debian-notices.md)
· [Bundled ONNX correspondence](../P0-05-supabase-image-license-inventory/onnxruntime-provenance.json)

The package records apply to the declared ELF dependencies in the locked
image. The source uses runtime ONNX loading, and this inspection did not
exercise the loader. Cargo static linkage, runtime checks, OCI publisher
signatures and complete license attribution remain open.
[Pinned ONNX declaration](https://github.com/supabase/edge-runtime/blob/db47af5264be7a6e649d9488cc4f3f0da16ff875/ext/ai/Cargo.toml#L35-L43)
