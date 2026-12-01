# P0-05 Edge compiler runtime relocation values

Resolve each of the 14 static relocation changes from the earlier
ARM64 Rust archive comparison. Use the exact archive objects and
locked Edge ELF. Bind the page and low-address operands to the
linked objects or to the equal file-backed literal. Bind all four
direct branch targets to the archive's local section symbol or the
versioned import through the ELF's PLT, GOT and dynamic records.
[Compiler runtime correspondence](../handoffs/P0-05-edge-compiler-runtime.md)
· [AArch64 ELF ABI](https://github.com/ARM-software/abi-aa/blob/2025Q4/aaelf64/aaelf64.rst)

Retain the static addresses, operands, file and symbol identities
and matching literal bytes. The runtime address selected by the
loader, historical build invocation and complete image attribution
remain open. Independently review and test the same final revision.
Replay the whole result and reject changed ELF or archive bytes,
invalid opcodes, mismatched operands and unrelated import slots.
