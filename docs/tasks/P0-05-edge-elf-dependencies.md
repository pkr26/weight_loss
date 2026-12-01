# P0-05 Edge ELF dependencies

Bind the native Edge executable, its separate debug file and the bundled
ONNX library to the locked Linux ARM64 image. Both existing image artifact
hashes and the image's latest filesystem entries must match. Use read-only
archive extraction, including checks for relevant OCI whiteouts. The
executable and debug file must match the recorded GNU build ID. Verify the
filename and CRC32 in `.gnu_debuglink` against the complete debug file, then
reject a changed-content control. The build ID and CRC32 check file pairing.
[Image lock](../../config/toolchain.P0-supabase-images.json)
· [Pinned split-debug build](https://github.com/supabase/edge-runtime/blob/db47af5264be7a6e649d9488cc4f3f0da16ff875/Dockerfile#L18-L43)
· [GNU separate debug files](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Separate-Debug-Files.html)

Read the interpreter, required shared library names, SONAMEs and embedded
search paths from the ELF files. Recursively follow each declared name
through the image's installed shared libraries. Verify each candidate
file and its Debian owner against the final filesystem, package status and
package file lists. Read the final `ld.so.cache` entries for those names
and resolve any aliases within the image. Multiple alias paths may resolve
to one installed file. Record matching file digests and exact package
versions for all resolved dependencies.
[ELF dynamic linking](https://gabi.xinuos.com/elf/08-dynamic.html#dynamic-section)
· [glibc cache entry format](https://github.com/bminor/glibc/blob/glibc-2.36/sysdeps/generic/dl-cache.h#L85-L99)
· [glibc cache header](https://github.com/bminor/glibc/blob/glibc-2.36/sysdeps/generic/dl-cache.h#L157-L184)

Obtain separate independent review and testing on the same final revision.
These checks inspect image data without starting the runtime. Rust static
linkage, runtime loading, OCI publisher signatures and full license
attribution still need evidence.
