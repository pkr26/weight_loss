"""Compare the locked Edge compiler-runtime witnesses to the ARM64 Rust release."""
import argparse
import base64
import configparser
import hashlib
from io import BytesIO
import json
from pathlib import Path
import runpy
import tarfile

import elftools
from elftools.elf.elffile import ELFFile
import tomli


VENDORED_SHA = "0e1dfb06a47904cb79ffc98246db2c6c65cb8a99925f9868e7b561e3fe106c80"
TARGET = "aarch64-unknown-linux-gnu"
STD_ARCHIVE_SHA = "1359ac1f3a123ae5da0ee9e47b98bb9e799578eefd9f347ff9bafd57a1d74a7f"
STD_ARCHIVE_URL = "https://static.rust-lang.org/dist/2024-10-17/rust-std-1.82.0-aarch64-unknown-linux-gnu.tar.xz"
RLIB = "libcompiler_builtins-6d60f560e3825be6.rlib"
RLIB_SHA = "d31a58c6f54abfe5868c8b91639bfbd3a91c331dba3559f8558a469407c719bb"
SOURCE_PACKET_SHA = "190c5950a301eeebd724149e2ddc6b6f0a26df074d6e360662aecc6f6e765963"
LLVM_COMMIT = "3a17f74904a74565c54cfac0d67026362d038698"
TOOL_VERSIONS = {"pyelftools": "0.32", "tomli": "2.2.1"}
IMMEDIATE_FIELDS = {
    275: ("R_AARCH64_ADR_PREL_PG_HI21", 0x60FFFFE0),
    277: ("R_AARCH64_ADD_ABS_LO12_NC", 0x003FFC00),
    278: ("R_AARCH64_LDST8_ABS_LO12_NC", 0x003FFC00),
    283: ("R_AARCH64_CALL26", 0x03FFFFFF),
    # The 64-bit load/store encodes address bits [11:3] in instruction bits [18:10].
    286: ("R_AARCH64_LDST64_ABS_LO12_NC", 0x0007FC00),
}


def require(condition, description):
    if not condition:
        raise ValueError(description)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def standard_archive(area, archive_path, toolchain, collector):
    manifest_area = area.parent / "P0-05-edge-rust-toolchain-notices"
    raw = toolchain["read_pinned"](manifest_area / "rust-release-manifest.toml.gz", toolchain["MANIFEST_SHA"])
    release = tomli.loads(raw.decode())["pkg"]["rust-std"]
    target = release["target"][TARGET]
    require(release["version"] == toolchain["VERSION"] and release["git_commit_hash"] == toolchain["COMMIT"]
            and target["available"] is True and target["xz_url"] == STD_ARCHIVE_URL
            and target["xz_hash"] == STD_ARCHIVE_SHA, "Unexpected Rust standard library release")
    payload = collector["load_archive"](archive_path, STD_ARCHIVE_SHA)
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        prefix = collector["Package"]("rust-std", f"1.82.0-{TARGET}", STD_ARCHIVE_SHA)
        entries = collector["crate_members"](archive, prefix)
        read = collector["read_member"]
        require(read(archive, entries["git-commit-hash"]).decode().strip() == toolchain["COMMIT"]
                and read(archive, entries["version"]).decode().strip() == toolchain["VERSION"],
                "Rust libstd distribution markers differ")
        path = f"rust-std-{TARGET}/lib/rustlib/{TARGET}/lib/{RLIB}"
        require([name for name in entries if name.endswith(".rlib") and "libcompiler_builtins-" in name] == [path],
                "Compiler-builtins archive membership differs")
        compiler = read(archive, entries[path])
    require(sha256(compiler) == RLIB_SHA, "Compiler-builtins archive SHA-256 differs")
    return compiler, path


def ar_members(data):
    require(data.startswith(b"!<arch>\n"), "Expected a regular GNU archive")
    cursor, names = 8, b""
    while cursor < len(data):
        header = data[cursor:cursor + 60]
        require(len(header) == 60 and header[58:] == b"`\n", "Invalid GNU archive header")
        name, size, offset = header[:16].rstrip(b" "), int(header[48:58]), cursor + 60
        end = offset + size
        require(0 <= size and end <= len(data), "GNU archive member exceeds its input")
        member = data[offset:end]
        if size % 2:
            require(data[end:end + 1] == b"\n", "Invalid GNU archive member padding")
        cursor = end + size % 2
        if name == b"//":
            names = member
            continue
        if name in {b"/", b"/SYM64/"}:
            continue
        if name.startswith(b"/"):
            index = int(name[1:])
            require(0 <= index < len(names) and (index == 0 or names[index - 1:index] == b"\n"),
                    "Invalid long GNU archive name offset")
            name = names[index:names.index(b"/\n", index)]
        elif name.endswith(b"/"):
            name = name[:-1]
        require(bool(name), "Empty GNU archive member name")
        yield name.decode(), offset, member


def linked_ranges(linked, paths):
    candidates = {path: [] for path in paths}
    for name, definitions in linked.functions.items():
        for address, size in definitions:
            for path, witness in paths.items():
                if address <= witness["address"] < witness["end_address"] <= address + size:
                    candidates[path].append((name, address, size))
    require(all(len(values) == 1 for values in candidates.values()), "Each witness must identify one linked function")
    require(all(len(linked.functions[values[0][0]]) == 1 for values in candidates.values()),
            "A witnessed function name has multiple linked definitions")
    return {path: values[0] for path, values in candidates.items()}


def runtime_objects(payload, symbols, elf_tools):
    matches, objects = {}, 0
    for member_name, offset, data in ar_members(payload):
        if member_name == "lib.rmeta":
            continue
        elf = ELFFile(BytesIO(data))
        require(elf_tools["is_aarch64"](elf) and elf["e_type"] == "ET_REL", f"Invalid ARM64 object {member_name}")
        objects += 1
        for name, index, start, size in elf_tools["function_symbols"](elf):
            if name in symbols:
                require(name not in matches, f"Ambiguous archive function {name}")
                matches[name] = (member_name, offset, data, elf, index, start, size)
    require(matches.keys() == symbols, "ARM64 runtime archive function inventory differs")
    return matches, objects


def text_relocations(elf, section_index, start, size):
    result = {}
    for relocation in elf.iter_sections():
        if relocation["sh_type"] not in {"SHT_REL", "SHT_RELA"} or relocation["sh_info"] != section_index:
            continue
        require(relocation["sh_type"] == "SHT_RELA", "Expected AArch64 relocation addends")
        symbols = elf.get_section(relocation["sh_link"])
        for entry in relocation.iter_relocations():
            offset = entry["r_offset"] - start
            if not 0 <= offset < size:
                continue
            kind = entry["r_info_type"]
            require(offset % 4 == 0 and offset + 4 <= size and offset not in result and kind in IMMEDIATE_FIELDS,
                    "Unsupported or overlapping instruction relocation")
            name, mask = IMMEDIATE_FIELDS[kind]
            result[offset] = {"relocation": name, "type": kind, "mask": mask,
                              "symbol": symbols.get_symbol(entry["r_info_sym"]).name, "addend": entry["r_addend"]}
    return result


def compare_instructions(original, shipped, relocations):
    require(len(original) == len(shipped) and len(original) % 4 == 0, "Differing or unaligned function sizes")
    changes = []
    for offset in range(0, len(original), 4):
        before = int.from_bytes(original[offset:offset + 4], "little")
        after = int.from_bytes(shipped[offset:offset + 4], "little")
        relocation = relocations.get(offset)
        mask = relocation["mask"] if relocation else 0
        require((before ^ after) & ~mask == 0, f"Code differs outside relocation bits at function offset {offset}")
        if before != after:
            changes.append({"offset": offset, "archive_word": before, "linked_word": after, **relocation})
    return changes


def debug_address_relocations(elf, program):
    debug_line = elf.get_section_by_name(".debug_line").data()
    relocation = elf.get_section_by_name(".rela.debug_line")
    symbols = elf.get_section(relocation["sh_link"])
    entries = sorted((item for item in relocation.iter_relocations()
                      if program.program_start_offset <= item["r_offset"] < program.program_end_offset),
                     key=lambda item: item["r_offset"])
    result = []
    for entry in entries:
        offset = entry["r_offset"]
        target = symbols.get_symbol(entry["r_info_sym"])
        require(entry["r_info_type"] == 257 and debug_line[offset - 3:offset] == b"\x00\x09\x02"
                and isinstance(target["st_shndx"], int), "Invalid DWARF set-address relocation")
        result.append((target["st_shndx"], target["st_value"] + entry["r_addend"], offset))
    return result


def debug_witness(elf, section_index, symbol_start, wanted, path, line, file_paths):
    matches = []
    dwarf = elf.get_dwarf_info()
    for unit in dwarf.iter_CUs():
        program = dwarf.line_program_for_CU(unit)
        if program is None:
            continue
        compilation_dir = unit.get_top_DIE().attributes["DW_AT_comp_dir"].value.decode()
        entries = program.get_entries()
        files = file_paths(program, compilation_dir)
        relocations = iter(debug_address_relocations(elf, program))
        section, reloc_offset, previous = None, None, None
        for entry in entries:
            if entry.is_extended and entry.command == 2:
                relocation = next(relocations, None)
                require(relocation is not None and entry.args == [relocation[1]], "DWARF address and relocation differ")
                section, _, reloc_offset = relocation
                previous = None
            state = entry.state
            if state is None:
                continue
            if (section == section_index and previous is not None and files.get(previous.file) == path
                    and previous.line == line):
                start, end = previous.address - symbol_start, state.address - symbol_start
                if (start, end) == wanted:
                    matches.append({"path": path, "line": line, "object_pc_range": [start, end],
                                    "debug_line_address_relocation_offset": reloc_offset,
                                    "compilation_directory": compilation_dir})
            if state.end_sequence:
                section, reloc_offset, previous = None, None, None
            else:
                previous = state
        require(next(relocations, None) is None, "Unmatched DWARF line address relocation")
    require(len(matches) == 1, f"Expected one exact archive object line witness for {path}")
    return matches[0]


def llvm_sources(area, toolchain, upstream, git_tools):
    packet = json.loads(toolchain["read_pinned"](area / "compiler-rt-source.json.gz", SOURCE_PACKET_SHA))
    blobs = {checksum: base64.b64decode(raw, validate=True) for checksum, raw in packet["blobs_base64"].items()}
    require(all(sha256(raw) == checksum for checksum, raw in blobs.items()), "LLVM source blob SHA-256 differs")
    toolchain_area = area.parent / "P0-05-edge-rust-toolchain-notices"
    root = toolchain["git_trees"](toolchain_area, upstream, git_tools)["rust"]
    settings = packet["rust_src_tree"]
    require(root[""]["src"] == (0o40000, settings["tree"])
            and git_tools["tree_hash"](settings["entries"]) == settings["tree"]
            and ("llvm-project", 0o160000, LLVM_COMMIT) in [tuple(row) for row in settings["entries"]],
            "LLVM submodule differs from the pinned Rust source tree")
    rust_packet = json.loads(toolchain["read_pinned"](toolchain_area / "source-git-packet.json.gz", toolchain["GIT_PACKET_SHA"]))
    modules = base64.b64decode(rust_packet["blobs_base64"][rust_packet["gitmodules_sha256"]])
    config = configparser.ConfigParser(interpolation=None)
    config.read_string(modules.decode())
    require(config['submodule "src/llvm-project"']["url"] == "https://github.com/rust-lang/llvm-project.git",
            "LLVM submodule URL differs")
    llvm = packet["llvm"]
    require(llvm["commit"]["method"] == "git_object", "Expected a raw LLVM commit object")
    _, accepted = upstream["verify_group"](f"github/rust-lang/llvm-project/{LLVM_COMMIT}", llvm, blobs,
                                          git_tools["git_hash"], git_tools["tree_hash"])
    return accepted


def verify(area, archive_path, executable):
    versions = {"pyelftools": elftools.__version__, "tomli": tomli.__version__}
    require(versions == TOOL_VERSIONS, "Expected pyelftools 0.32 and Tomli 2.2.1")
    evidence = area.parent
    toolchain = runpy.run_path(evidence / "P0-05-edge-rust-toolchain-notices/verify-rust-source.py")
    collector = runpy.run_path(evidence / "P0-05-edge-registry-notices/crate-notices.py")
    upstream = runpy.run_path(evidence / "P0-05-edge-registry-upstream-notices/verify-upstream.py")
    git_tools = runpy.run_path(evidence / "P0-05-edge-v8-notices/verify-notices.py")
    elf_tools = runpy.run_path(evidence / "P0-05-edge-v8-archive/compare-v8-code.py")
    file_paths = runpy.run_path(evidence / "P0-05-edge-rust-linkage/edge-rust-witnesses.py")["file_paths"]
    paths = json.loads(toolchain["read_pinned"](evidence / "P0-05-edge-rust-vendored/verification.json.gz",
                                               VENDORED_SHA))["alternate_cargo_paths"]
    require(len(paths) == 7, "Expected seven alternate compiler-runtime paths")
    sources = llvm_sources(area, toolchain, upstream, git_tools)
    library, library_path = standard_archive(area, archive_path, toolchain, collector)
    with executable.open("rb") as elf:
        linked = elf_tools["load_executable"](elf)
    by_path = linked_ranges(linked, paths)
    wanted = {symbol[0] for symbol in by_path.values()}
    require(len(wanted) == 6, "Expected six distinct linked compiler-runtime functions")
    objects, object_count = runtime_objects(library, wanted, elf_tools)

    functions, line_witnesses = {}, {}
    for path, (symbol, address, size) in by_path.items():
        member, archive_offset, raw, elf, index, start, object_size = objects[symbol]
        section = elf.get_section(index)
        previous = paths[path]
        object_offset = section["sh_offset"] + start
        require(size == object_size and elf_tools["executable_section"](section)
                and 0 <= start < start + size <= section["sh_size"]
                and 0 <= object_offset < object_offset + size <= len(raw)
                and all(value % 4 == 0 for value in (size, start, address)), f"Comparand bounds differ for {symbol}")
        text_offset = address - linked.virtual_start
        require(0 <= text_offset < text_offset + size <= len(linked.code), f"Linked bytes are outside text for {symbol}")
        if symbol not in functions:
            original = raw[object_offset:object_offset + size]
            require(original == section.data()[start:start + size], f"Object text is not file-backed for {symbol}")
            shipped = linked.code[text_offset:text_offset + size]
            relocations = text_relocations(elf, index, start, size)
            changes = compare_instructions(original, shipped, relocations)
            functions[symbol] = {
                "archive_member": member, "archive_member_offset": archive_offset, "member_sha256": sha256(raw),
                "member_file_offset": object_offset, "section": section.name, "bytes": size,
                "linked_address": address, "linked_file_offset": linked.file_offset + text_offset,
                "archive_code_sha256": sha256(original), "linked_code_sha256": sha256(shipped),
                "identical_bytes": not changes, "applied_comparison_masks": relocations, "changed_instruction_words": changes,
            }
        extent = previous["address"] - address, previous["end_address"] - address
        official = debug_witness(elf, index, start, extent, path, previous["line"], file_paths)
        source_path = "compiler-rt/" + previous["archive_path"]
        source = sources[source_path]
        lines = source.splitlines(keepends=True)
        line = previous["line"]
        require(1 <= line <= len(lines), f"Pinned LLVM source line unavailable for {source_path}")
        line_witnesses[path] = {"symbol": symbol, **official, "llvm_source_path": source_path,
                                "llvm_source_sha256": sha256(source), "llvm_source_line_sha256": sha256(lines[line - 1])}
    return {"executable_sha256": elf_tools["EXECUTABLE_SHA"], "prior_vendored_report_sha256": VENDORED_SHA,
            "rust_std_artifact_sha256": STD_ARCHIVE_SHA, "rust_std_artifact_url": STD_ARCHIVE_URL,
            "rlib_archive_path": library_path, "rlib_sha256": RLIB_SHA, "rlib_objects_read": object_count,
            "compiler_rt_source_packet_sha256": SOURCE_PACKET_SHA, "llvm_candidate_commit": LLVM_COMMIT,
            "llvm_notice_sha256": sha256(sources["compiler-rt/LICENSE.TXT"]),
            "reader_versions": versions,
            "functions": functions, "line_witnesses": line_witnesses,
            "actual_runtime_build_root_verified": False, "complete_compiler_runtime_attribution": False,
            "publisher_signature_verified": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rust-std", type=Path, required=True)
    parser.add_argument("--executable", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = verify(Path(__file__).resolve().parent, args.rust_std, args.executable)
    except (OSError, KeyError, ValueError, EOFError, configparser.Error, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
