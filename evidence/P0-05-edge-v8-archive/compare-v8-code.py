"""Compare named, relocation-free AArch64 function bytes in two pinned artifacts."""
import argparse
from collections import Counter, defaultdict
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
from typing import NamedTuple

import elftools
from elftools.elf.constants import P_FLAGS, SH_FLAGS
from elftools.elf.elffile import ELFFile


EXECUTABLE_SHA = "43175d385f8ba76be634c0f37857a5744dc92b275b4b3c9f45abbbee8cef97b9"
ARCHIVE_SHA = "f18ba92a45b2167f2867e45b13372281d830bc8463cc4e465bb3929e69086075"
ARCHIVE_SIZE = 139633896
MINIMUM_FUNCTION_BYTES = 32


class LinkedText(NamedTuple):
    code: bytes
    virtual_start: int
    file_offset: int
    functions: dict[str, list[tuple[int, int]]]


def require_digest(stream, expected, description):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    stream.seek(0)
    if digest.hexdigest() != expected:
        raise ValueError(f"{description} does not match its pinned SHA-256")


def archive_members(stream):
    if stream.read(8) != b"!<arch>\n":
        raise ValueError("Expected a regular GNU archive")
    long_names = b""
    while stream.tell() < ARCHIVE_SIZE:
        header = stream.read(60)
        if len(header) != 60 or header[58:] != b"`\n":
            raise ValueError("Invalid GNU archive member header")
        name = header[:16].rstrip(b" ")
        size = int(header[48:58])
        offset = stream.tell()
        if not 0 <= size <= ARCHIVE_SIZE - offset:
            raise ValueError("Archive member extends outside the pinned archive")
        data = stream.read(size)
        if len(data) != size or (size % 2 and stream.read(1) != b"\n"):
            raise ValueError("Truncated or unaligned GNU archive member")
        if name == b"//":
            long_names = data
            continue
        if name in {b"/", b"/SYM64/"}:
            continue
        if name.startswith(b"/"):
            index = int(name[1:])
            if not 0 <= index < len(long_names) or (index and long_names[index - 1:index] != b"\n"):
                raise ValueError("Invalid GNU archive long name offset")
            name = long_names[index:long_names.index(b"/\n", index)]
        elif name.endswith(b"/"):
            name = name[:-1]
        if not name:
            raise ValueError("Empty GNU archive object name")
        yield name.decode("utf-8", errors="surrogateescape"), offset, data
    if stream.tell() != ARCHIVE_SIZE or stream.read(1):
        raise ValueError("Uncompressed archive length differs from the pinned release")


def is_aarch64(elf):
    return elf.elfclass == 64 and elf.little_endian and elf["e_machine"] == "EM_AARCH64"


def executable_section(section):
    flags = SH_FLAGS.SHF_ALLOC | SH_FLAGS.SHF_EXECINSTR
    return section["sh_type"] == "SHT_PROGBITS" and section["sh_flags"] & flags == flags


def function_symbols(elf):
    table = elf.get_section_by_name(".symtab")
    if table is None:
        raise ValueError("Expected a native symbol table")
    for symbol in table.iter_symbols():
        section = symbol["st_shndx"]
        if symbol.name and symbol["st_info"]["type"] == "STT_FUNC" and isinstance(section, int):
            yield symbol.name, section, symbol["st_value"], symbol["st_size"]


def load_executable(stream):
    require_digest(stream, EXECUTABLE_SHA, "Locked Edge executable")
    elf = ELFFile(stream)
    if not is_aarch64(elf) or elf["e_type"] not in {"ET_EXEC", "ET_DYN"}:
        raise ValueError("Expected a linked AArch64 ELF")
    text = elf.get_section_by_name(".text")
    start = text["sh_addr"]
    end = start + text["sh_size"]
    if not executable_section(text) or not any(
        segment["p_type"] == "PT_LOAD" and segment["p_flags"] & P_FLAGS.PF_X
        and segment["p_vaddr"] <= start < end <= segment["p_vaddr"] + segment["p_filesz"]
        and segment["p_offset"] + start - segment["p_vaddr"] == text["sh_offset"]
        for segment in elf.iter_segments()
    ):
        raise ValueError("Expected Edge text bytes in a file-backed executable segment")
    text_index = elf.get_section_index(".text")
    names = defaultdict(list)
    for name, section, address, size in function_symbols(elf):
        if section == text_index:
            names[name].append((address, size))
    return LinkedText(text.data(), start, text["sh_offset"], names)


def compare_object(data, member, linked, candidates):
    obj = ELFFile(BytesIO(data))
    if not is_aarch64(obj) or obj["e_type"] != "ET_REL":
        raise ValueError(f"Expected AArch64 relocatable object in {member['name']}")
    relocated_sections = {
        section["sh_info"] for section in obj.iter_sections()
        if section["sh_type"] in {"SHT_REL", "SHT_RELA"} and section["sh_size"] > 0
    }
    for name, section_index, offset, size in function_symbols(obj):
        linked_defs = linked.functions.get(name)
        if not linked_defs:
            continue
        row = {"member": member, "section_offset": offset, "object_size": size}
        candidates[name].append(row)
        if len(linked_defs) != 1:
            row["result"] = "ambiguous_linked_name"
            continue
        address, linked_size = linked_defs[0]
        row.update(linked_address=address, linked_size=linked_size)
        if size != linked_size:
            row["result"] = "different_size"
            continue
        if size < MINIMUM_FUNCTION_BYTES:
            row["result"] = "short_function"
            continue
        if section_index in relocated_sections:
            row["result"] = "object_section_has_relocations"
            continue
        section = obj.get_section(section_index)
        row["section"] = section.name
        object_offset = section["sh_offset"] + offset
        linked_offset = address - linked.virtual_start
        if (not executable_section(section) or not 0 <= offset < offset + size <= section["sh_size"]
                or not 0 <= object_offset < object_offset + size <= len(data)
                or not 0 <= linked_offset < linked_offset + size <= len(linked.code)
                or any(value % 4 for value in (size, offset, address))):
            row["result"] = "noncomparable_range"
            continue
        body = data[object_offset:object_offset + size]
        if body != linked.code[linked_offset:linked_offset + size]:
            row["result"] = "different_bytes"
            continue
        row.update(result="exact_bytes", object_file_offset=object_offset,
                   linked_file_offset=linked.file_offset + linked_offset,
                   code_sha256=hashlib.sha256(body).hexdigest())


def compare(executable, compressed):
    require_digest(compressed, ARCHIVE_SHA, "Published Rusty V8 archive")
    linked = load_executable(executable)
    candidates = defaultdict(list)
    members = 0
    with gzip.GzipFile(fileobj=compressed) as archive:
        for name, offset, data in archive_members(archive):
            members += 1
            member = {"name": name, "archive_offset": offset, "size": len(data)}
            compare_object(data, member, linked, candidates)

    results = Counter()
    matches = []
    for name, definitions in sorted(candidates.items()):
        if len(definitions) != 1:
            results["ambiguous_archive_name"] += 1
            continue
        row = definitions[0]
        results[row["result"]] += 1
        if row["result"] == "exact_bytes":
            matches.append({"symbol": name, **row})
    return {
        "executable_sha256": EXECUTABLE_SHA,
        "published_gzip_sha256": ARCHIVE_SHA,
        "uncompressed_archive_size": ARCHIVE_SIZE,
        "tool": {"pyelftools": elftools.__version__},
        "linked_text_range": [linked.virtual_start, linked.virtual_start + len(linked.code)],
        "linked_text_file_offset": linked.file_offset,
        "archive_objects": members,
        "common_function_names": len(candidates),
        "minimum_function_bytes": MINIMUM_FUNCTION_BYTES,
        "result_counts": dict(sorted(results.items())),
        "distinct_matching_objects": len({row["member"]["archive_offset"] for row in matches}),
        "distinct_linked_addresses": len({row["linked_address"] for row in matches}),
        "exact_matches": matches,
        "complete_native_inventory": False,
        "publisher_signature_verified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if elftools.__version__ != "0.32":
        parser.error("Expected pyelftools 0.32")
    try:
        with args.executable.open("rb") as executable, args.archive.open("rb") as archive:
            report = compare(executable, archive)
    except (OSError, ValueError, EOFError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
