"""Find versioned Rust code witnesses in the locked ARM64 Edge image."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import posixpath
import re
import struct
from urllib.parse import urlsplit
import zlib

import elftools
from elftools.elf.elffile import ELFFile
import tomli


UPSTREAM_COMMIT = "db47af5264be7a6e649d9488cc4f3f0da16ff875"
UPSTREAM_TREE = "9091dae98476c241ee383ad283a75542bb75f4ea"
TREE_SHA256 = "4d3fc71f35e1b32b9f79909a6e1d748e60bc01caf79c34ad47c0e062f7967648"
LOCK_SHA256 = "e64891d7b2aa7bba1f5356a03e6a23ec3766858b770ad365d67d363fb8bd9d0c"
ELF_RECEIPT_SHA256 = "c4a9c8299cf1939ce703c0c037d09b03d57a785d1aa70c1ad302d4add7509e1e"
TOOL_VERSIONS = {"pyelftools": "0.32", "tomli": "2.2.1"}
CRATES_IO = "registry+https://github.com/rust-lang/crates.io-index"
REGISTRY_PATH = re.compile(r"^/usr/local/cargo/registry/src/index\.crates\.io-[a-f0-9]{16}/([^/]+)/")
GIT_PATH = re.compile(r"^/usr/local/cargo/git/checkouts/([^/]+)-[a-f0-9]{16}/([a-f0-9]{7,40})/")
RUST_LIBRARY_PATH = re.compile(r"^/rustc/([a-f0-9]{40})/library/([^/]+)/")
WORKSPACE = "/usr/src/edge-runtime/"


def fingerprint(stream):
    sha = hashlib.sha256()
    crc = 0
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        sha.update(chunk)
        crc = zlib.crc32(chunk, crc)
    stream.seek(0)
    return sha.hexdigest(), crc


def build_id(elf):
    notes = elf.get_section_by_name(".note.gnu.build-id").iter_notes()
    identities = [note["n_desc"] for note in notes if note["n_type"] == "NT_GNU_BUILD_ID"]
    if len(identities) != 1:
        raise ValueError("Expected one GNU build ID")
    return identities[0]


def bind_elf_pair(binary_stream, debug_stream, receipt):
    binary_hash, _ = fingerprint(binary_stream)
    debug_hash, debug_crc = fingerprint(debug_stream)
    objects = receipt["image"]["elf_members"]
    expected = receipt["paired_debug"]
    if (binary_hash != objects["usr/local/bin/edge-runtime"]["sha256"]
            or debug_hash != objects["usr/local/bin/edge-runtime.debug"]["sha256"]):
        raise ValueError("Executable or debug companion differs from the locked image receipt")
    binary = ELFFile(binary_stream)
    debug = ELFFile(debug_stream)
    for elf in (binary, debug):
        if (elf.elfclass != 64 or not elf.little_endian or elf["e_machine"] != "EM_AARCH64"
                or build_id(elf) != expected["gnu_build_id"]):
            raise ValueError("ELF architecture or build ID differs from the receipt")
    debuglink = binary.get_section_by_name(".gnu_debuglink").data()
    filename, _ = debuglink.split(b"\0", 1)
    crc_offset = (len(filename) + 4) & ~3
    if (filename.decode() != expected["filename"] or len(debuglink) != crc_offset + 4
            or struct.unpack_from("<I", debuglink, crc_offset)[0] != debug_crc
            or f"{debug_crc:08x}" != expected["computed_crc32"]):
        raise ValueError("GNU debuglink does not bind the full debug companion")
    text = binary.get_section_by_name(".text")
    start = text["sh_addr"]
    end = start + text["sh_size"]
    file_backed = any(
        segment["p_type"] == "PT_LOAD" and segment["p_flags"] & 1
        and segment["p_vaddr"] <= start < end <= segment["p_vaddr"] + segment["p_filesz"]
        and segment["p_offset"] + start - segment["p_vaddr"] == text["sh_offset"]
        for segment in binary.iter_segments()
    )
    if text["sh_type"] != "SHT_PROGBITS" or not text["sh_flags"] & 4 or not file_backed:
        raise ValueError("The executable text is not file-backed executable code")
    return debug, {
        "executable_sha256": binary_hash,
        "debug_sha256": debug_hash,
        "gnu_build_id": expected["gnu_build_id"],
        "debuglink_crc32": f"{debug_crc:08x}",
        "text_start": start,
        "text_end": end,
        "auditable_section": {
            "executable": binary.get_section_by_name(".dep-v0") is not None,
            "debug": debug.get_section_by_name(".dep-v0") is not None,
        },
    }


def display_string(value):
    return value.decode("utf-8", errors="surrogateescape")


def file_paths(program, comp_dir):
    zero_based = program.header.version >= 5
    start = 0 if zero_based else 1
    directories = {index: display_string(directory) for index, directory
                   in enumerate(program.header.include_directory, start=start)}
    if zero_based:
        comp_dir = directories.get(0, "")
        if 0 in directories:
            directories[0] = ""
    else:
        directories[0] = ""
    files = {}
    for index, item in enumerate(program.header.file_entry, start=start):
        name = display_string(item.name)
        if not name.startswith("/"):
            directory = directories.get(item.dir_index)
            if directory is None:
                continue
            name = posixpath.join(comp_dir, directory, name)
        files[index] = posixpath.normpath(name)
    return files


def collect_paths(dwarf, start, end):
    stats = Counter()
    producers = Counter()
    versions = Counter()
    paths = {}
    for unit in dwarf.iter_CUs():
        stats["compilation_units"] += 1
        attributes = unit.get_top_DIE().attributes
        producer = attributes.get("DW_AT_producer")
        if producer is not None:
            producers[display_string(producer.value)] += 1
        program = dwarf.line_program_for_CU(unit)
        if program is None:
            stats["units_without_lines"] += 1
            continue
        versions[str(program.header.version)] += 1
        directory = attributes.get("DW_AT_comp_dir")
        comp_dir = display_string(directory.value) if directory is not None else ""
        entries = program.get_entries()
        files = file_paths(program, comp_dir)
        previous = None
        for entry in entries:
            now = entry.state
            if now is None:
                continue
            stats["rows"] += 1
            if previous is not None:
                if previous.address >= now.address:
                    stats["empty_or_reversed_intervals"] += 1
                elif not start <= previous.address < now.address <= end:
                    stats["intervals_outside_executable_text"] += 1
                elif previous.line <= 0:
                    stats["text_intervals_without_source_line"] += 1
                elif previous.file not in files:
                    stats["text_intervals_without_source_file"] += 1
                else:
                    file = files[previous.file]
                    stats["witness_intervals"] += 1
                    if file not in paths:
                        paths[file] = {"intervals": 0, "witness": None}
                    result = paths[file]
                    result["intervals"] += 1
                    if result["witness"] is None or previous.address < result["witness"]["address"]:
                        result["witness"] = {
                            "address": previous.address,
                            "end_address": now.address,
                            "line": previous.line,
                            "compilation_unit": unit.cu_offset,
                            "file": file,
                        }
            previous = None if now.end_sequence else now
    return paths, dict(stats), dict(producers), dict(versions)


def source_inventory(lock, workspace_files, paths):
    registry = {}
    git_revisions = defaultdict(list)
    source_counts = Counter()
    for package in lock["package"]:
        source = package.get("source", "")
        name = package["name"]
        version = package["version"]
        if source == CRATES_IO:
            source_counts["crates_io"] += 1
            directory = f"{name}-{version}"
            if directory in registry:
                raise ValueError(f"Ambiguous crates.io package directory: {directory}")
            registry[directory] = {
                "name": name, "version": version, "source": source, "checksum": package["checksum"]
            }
        elif source.startswith("git+"):
            source_counts["git"] += 1
            url, revision = source.rsplit("#", 1)
            repository = posixpath.basename(urlsplit(url[4:]).path.rstrip("/")).removesuffix(".git")
            git_revisions[(repository, url, revision)].append({"name": name, "version": version})
        else:
            source_counts["other"] += 1

    witnesses = {}
    unattributed = {}
    for file, evidence in sorted(paths.items()):
        registry_match = REGISTRY_PATH.match(file)
        git_match = GIT_PATH.match(file)
        toolchain_match = RUST_LIBRARY_PATH.match(file)
        details = {}
        if registry_match and registry_match[1] in registry:
            category, identity = "crates_io", registry_match[1]
            details = registry[identity]
        elif git_match:
            checkout, prefix = git_match.groups()
            candidates = [key for key in git_revisions if key[0] == checkout and key[2].startswith(prefix)]
            if len(candidates) != 1:
                unattributed[file] = evidence
                continue
            repository, source, revision = candidates[0]
            category, identity = "git_revision", f"{source}#{revision}"
            details = {"repository": repository, "source": source, "revision": revision,
                       "lock_candidates": git_revisions[candidates[0]]}
        elif toolchain_match:
            commit, library = toolchain_match.groups()
            category, identity = "rust_toolchain", f"{commit}/{library}"
            details = {"commit": commit, "library": library}
        elif file.startswith(WORKSPACE) and file[len(WORKSPACE):] in workspace_files:
            category, identity = "edge_workspace", UPSTREAM_COMMIT
        else:
            unattributed[file] = evidence
            continue
        group = witnesses.setdefault((category, identity), {
            "category": category, "identity": identity, "identity_details": details,
            "files": 0, "intervals": 0, "witness": None,
        })
        group["files"] += 1
        group["intervals"] += evidence["intervals"]
        witness = evidence["witness"]
        if group["witness"] is None or witness["address"] < group["witness"]["address"]:
            group["witness"] = witness

    observed_registry = {identity for category, identity in witnesses if category == "crates_io"}
    return {
        "locked_source_counts": dict(source_counts),
        "witnesses": [witnesses[key] for key in sorted(witnesses)],
        "lock_registry_without_witness": sorted(registry.keys() - observed_registry),
        "unattributed_source_files": unattributed,
    }


def checked_bytes(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"{path.name} differs from the pinned input digest")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "debug", "lock", "upstream-tree", "elf-receipt"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    versions = {"pyelftools": elftools.__version__, "tomli": tomli.__version__}
    if versions != TOOL_VERSIONS:
        parser.error(f"Expected parser versions {TOOL_VERSIONS}")
    try:
        lock = tomli.loads(checked_bytes(args.lock, LOCK_SHA256).decode())
        tree = json.loads(checked_bytes(args.upstream_tree, TREE_SHA256))
        if tree["sha"] != UPSTREAM_TREE or tree["truncated"] is not False:
            raise ValueError("Expected the complete pinned upstream tree")
        workspace_files = {entry["path"] for entry in tree["tree"]
                           if entry["type"] == "blob" and entry["mode"] in {"100644", "100755"}}
        receipt = json.loads(checked_bytes(args.elf_receipt, ELF_RECEIPT_SHA256))
        with args.binary.open("rb") as binary_stream, args.debug.open("rb") as debug_stream:
            debug, identity = bind_elf_pair(binary_stream, debug_stream, receipt)
            paths, stats, producers, dwarf_versions = collect_paths(
                debug.get_dwarf_info(), identity["text_start"], identity["text_end"])
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps({
        "upstream_commit": UPSTREAM_COMMIT,
        "upstream_git_tree": UPSTREAM_TREE,
        "upstream_tree_json_sha256": TREE_SHA256,
        "cargo_lock_sha256": LOCK_SHA256,
        "elf_receipt_sha256": ELF_RECEIPT_SHA256,
        "tools": versions,
        "elf": identity,
        "dwarf": {"counts": stats, "producers": producers, "line_table_versions": dwarf_versions},
        "attribution": source_inventory(lock, workspace_files, paths),
        "complete_static_link_inventory": False,
        "publisher_signature_verified": False,
    }, indent=2))


if __name__ == "__main__":
    main()
