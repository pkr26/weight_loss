# P0-05 Edge V8 archive correspondence

Bind the locked Linux ARM64 Edge executable to its previous ELF receipt.
Check the Edge source revision's Cargo lock and configured archive mirror
against the Rusty V8 `v130.0.7` release. Verify the exact published asset
size and SHA-256. Record the Rusty V8 commit and the pinned V8 gitlink.
[Paired Edge ELF receipt](../../evidence/P0-05-edge-elf-dependencies/closure.json)
· [Pinned Edge Cargo mirror](https://github.com/supabase/edge-runtime/blob/db47af5264be7a6e649d9488cc4f3f0da16ff875/.cargo/config.toml)
· [Rusty V8 release](https://github.com/supabase/rusty_v8/releases/tag/v130.0.7)

Read the GNU archive and ELF symbol tables without executing either input.
Compare same-name machine-code bodies that have unique definitions in
the compared symbol sets, matching size, aligned ranges and no relocations
in the archive section. Require independently file-backed executable text
for the linked bytes. Retain the counts for all common-name outcomes and
the object and linked offsets and code digest for every exact match.
[ELF symbol table](https://gabi.xinuos.com/elf/05-symtab.html)
· [ELF relocation fields](https://gabi.xinuos.com/elf/06-reloc.html)

Obtain independent review and testing on the same exact revision. Replay
the complete match report, independently compare representative bytes and
reject changed inputs. The acceptance covers positive code correspondence.
The complete link map, manual publisher build invocation, remaining
license notices, corresponding sources and publisher signatures remain
separate P0-05 work.
