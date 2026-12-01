# P0-05 Edge Rust source witnesses

Identify versioned Cargo package source paths that have code addresses in
the exact ARM64 Edge executable. Recheck the executable and paired debug
hashes, GNU build ID, debug filename and full companion CRC32. Record
whether either file has embedded `cargo-auditable` metadata. Use the Docker
image's recorded upstream revision, exact Cargo.lock bytes and complete Git
tree for resolving paths. Record the BuildKit statement's signature status.
[Image lock](../../config/toolchain.P0-supabase-images.json)
· [ELF closure receipt](../../evidence/P0-05-edge-elf-dependencies/closure.json)
· [Pinned build recipe](https://github.com/supabase/edge-runtime/blob/db47af5264be7a6e649d9488cc4f3f0da16ff875/Dockerfile#L18-L43)

Use positive DWARF line intervals contained in file-backed executable text.
Resolve source paths through the line table and compilation directory. Match
crates.io name and version against the lock and record its checksum. Require matching
repository stem and an unambiguous revision prefix for Git checkout paths.
Record repository-level witnesses with their possible Cargo packages.
Require a regular tracked path for workspace witnesses and keep Rust toolchain
paths separate. Retain every unmatched normalized path and each registry lock
entry without a witness. Report address and source line for each group.
[DWARF standard](https://dwarfstd.org/dwarf5std.html)
· [DWARF directory clarification](https://dwarfstd.org/errata-dwarf5.html)
· [LLVM DWARF tools](https://llvm.org/docs/CommandGuide/llvm-dwarfdump.html)

Require independent review and testing on the same exact revision. The
independent test should replay the full scan, spot-check representative
addresses with LLVM and reject changed inputs. The evidence covers positive
code-address matches. Complete static and dynamic attribution, corresponding
sources, license notices and publisher signature verification remain open.
