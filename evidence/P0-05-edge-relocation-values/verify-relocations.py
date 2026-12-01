"""Resolve the static relocation values in the locked Edge compiler-runtime witnesses."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import tarfile

import elftools
from elftools.elf.elffile import ELFFile
import tomli


RUNTIME_REPORT_SHA = "5a851d73128486b1a73e1a8c63692134130c53eff204b4179d39fb8811830497"
PAGE_SIZE = 4096


def require(condition, message):
    if not condition:
        raise ValueError(message)


def signed(value, width):
    sign = 1 << (width - 1)
    return (value ^ sign) - sign


def adrp_page(word, place):
    require(word & 0x9F000000 == 0x90000000, "Expected an ADRP instruction")
    immediate = ((word >> 5) & 0x7FFFF) << 2 | ((word >> 29) & 3)
    return (place & -PAGE_SIZE) + signed(immediate, 21) * PAGE_SIZE


def low_offset(word, kind):
    opcodes = {277: (0xFFC00000, 0x91000000, 0), 278: (0xFF800000, 0x39000000, 0),
               286: (0xFF800000, 0xF9000000, 3)}
    mask, opcode, shift = opcodes[kind]
    require(word & mask == opcode, "Unexpected low-address instruction")
    offset = ((word >> 10) & 0xFFF) << shift
    require(offset < PAGE_SIZE, "Low-address immediate exceeds its ELF page")
    return offset


def branch_target(word, place):
    require(word & 0xFC000000 == 0x94000000, "Expected a direct BL instruction")
    return place + signed(word & 0x03FFFFFF, 26) * 4


def elf_name_hash(name):
    result = 0
    for byte in name.encode("ascii"):
        result = (result << 4) + byte
        high = result & 0xF0000000
        result = (result ^ (high >> 24)) & ~high
    return result


def file_span(elf, section, address, size):
    start = section["sh_addr"]
    offset = address - start
    require(section["sh_type"] != "SHT_NOBITS" and section["sh_flags"] & 2
            and 0 <= offset < offset + size <= section["sh_size"], f"Address is outside {section.name}")
    require(any(segment["p_type"] == "PT_LOAD" and (not section["sh_flags"] & 4 or segment["p_flags"] & 1)
                and segment["p_vaddr"] <= address
                and address + size <= segment["p_vaddr"] + segment["p_filesz"]
                and segment["p_offset"] + address - segment["p_vaddr"] == section["sh_offset"] + offset
                for segment in elf.iter_segments()), f"{section.name} bytes are outside the loadable file image")
    elf.stream.seek(section["sh_offset"] + offset)
    data = elf.stream.read(size)
    require(len(data) == size, f"Truncated file-backed span in {section.name}")
    return data


def object_relocations(obj, section_index, start, size):
    result = {}
    for section in obj.iter_sections():
        if section["sh_type"] != "SHT_RELA" or section["sh_info"] != section_index:
            continue
        require(section["sh_link"] == obj.get_section_index(".symtab"), "Unexpected object relocation symbol table")
        symbols = obj.get_section(section["sh_link"])
        for entry in section.iter_relocations():
            offset = entry["r_offset"] - start
            if 0 <= offset < size:
                require(offset not in result, "Multiple object relocations apply to one instruction")
                result[offset] = (entry, symbols.get_symbol(entry["r_info_sym"]))
    return result


def loader_tables(elf):
    dynamic = elf.get_section_by_name(".dynamic")
    table = elf.get_section_by_name(".rela.plt")
    symbols = elf.get_section_by_name(".dynsym")
    strings = elf.get_section_by_name(".dynstr")
    versions = elf.get_section_by_name(".gnu.version")
    needed = elf.get_section_by_name(".gnu.version_r")
    got = elf.get_section_by_name(".got")
    require((dynamic["sh_type"], table["sh_type"], symbols["sh_type"], strings["sh_type"],
             versions["sh_type"], needed["sh_type"], got["sh_type"]) ==
            ("SHT_DYNAMIC", "SHT_RELA", "SHT_DYNSYM", "SHT_STRTAB", "SHT_GNU_versym", "SHT_GNU_verneed", "SHT_PROGBITS"),
            "Unexpected loader section types")
    require(table["sh_link"] == versions["sh_link"] == elf.get_section_index(".dynsym")
            and dynamic["sh_link"] == symbols["sh_link"] == needed["sh_link"] == elf.get_section_index(".dynstr")
            and table["sh_info"] == elf.get_section_index(".got"), "Unexpected loader section binding")
    segments = [segment for segment in elf.iter_segments() if segment["p_type"] == "PT_DYNAMIC"]
    require(len(segments) == 1 and segments[0]["p_offset"] == dynamic["sh_offset"]
            and segments[0]["p_vaddr"] == dynamic["sh_addr"]
            and segments[0]["p_filesz"] == segments[0]["p_memsz"] == dynamic["sh_size"],
            "The dynamic section differs from the loader segment")
    for section in (dynamic, table, symbols, strings, versions, needed):
        file_span(elf, section, section["sh_addr"], section["sh_size"])
    wanted = {
        "DT_JMPREL": table["sh_addr"], "DT_PLTRELSZ": table["sh_size"], "DT_PLTREL": 7, "DT_PLTGOT": got["sh_addr"],
        "DT_SYMTAB": symbols["sh_addr"], "DT_SYMENT": symbols["sh_entsize"],
        "DT_STRTAB": strings["sh_addr"], "DT_STRSZ": strings["sh_size"],
        "DT_VERSYM": versions["sh_addr"], "DT_VERNEED": needed["sh_addr"], "DT_VERNEEDNUM": needed["sh_info"],
    }
    dynamic_tags = list(dynamic.iter_tags())
    matched = [tag for tag in dynamic_tags if tag.entry.d_tag in wanted]
    require(len(matched) == len(wanted) and {tag.entry.d_tag: tag.entry.d_val for tag in matched} == wanted,
            "The dynamic table identifies different import tables")
    require(sum(tag.needed == "libc.so.6" for tag in dynamic_tags if tag.entry.d_tag == "DT_NEEDED") == 1,
            "The dynamic table does not require libc.so.6 exactly once")
    return table, symbols, versions, needed, got, wanted


def getauxval_stub(elf, target):
    plt = elf.get_section_by_name(".plt")
    require(plt["sh_flags"] & 4 and target % 16 == 0, "Expected a 16-byte aligned executable PLT slot")
    stub = file_span(elf, plt, target, 16)
    page, load, add, branch = (int.from_bytes(stub[index:index + 4], "little") for index in range(0, 16, 4))
    require(page & 31 == 16 and load & 0xFFC003FF == 0xF9400211
            and add & 0xFFC003FF == 0x91000210 and branch == 0xD61F0220,
            "Unexpected AArch64 PLT entry registers or instructions")
    offset = low_offset(load, 286)
    require(low_offset(add, 277) == offset, "PLT load and address point at different GOT offsets")
    slot = adrp_page(page, target) + offset
    require(slot % 8 == 0, "Unaligned PLT GOT slot")
    table, symbols, versions, needed, got, tags = loader_tables(elf)
    file_span(elf, got, slot, 8)
    matches = [(index, row) for index, row in enumerate(table.iter_relocations()) if row["r_offset"] == slot]
    require(len(matches) == 1, "PLT GOT slot does not resolve uniquely")
    index, row = matches[0]
    symbol = symbols.get_symbol(row["r_info_sym"])
    require(row["r_info_type"] == 1026 and row["r_addend"] == 0
            and symbol.name == "getauxval" and symbol["st_shndx"] == "SHN_UNDEF"
            and symbol["st_info"]["type"] == "STT_FUNC" and symbol["st_info"]["bind"] == "STB_GLOBAL"
            and symbol["st_other"]["visibility"] == "STV_DEFAULT", "PLT slot does not import getauxval")
    version_index = versions.get_symbol(row["r_info_sym"]).entry.ndx
    version_rows = [(version, aux) for version, values in needed.iter_versions() for aux in values
                    if aux.entry.vna_other == version_index]
    require(len(version_rows) == 1, "Expected one required getauxval symbol version")
    version, auxiliary = version_rows[0]
    require(version.name == "libc.so.6" and auxiliary.name == "GLIBC_2.17" and version.entry.vn_version == 1
            and auxiliary.entry.vna_flags == 0 and auxiliary.entry.vna_hash == elf_name_hash(auxiliary.name),
            "The getauxval import version differs")
    return {"kind": "dynamic_import_stub", "symbol": symbol.name, "address": target, "got_slot": slot,
            "plt_words": [page, load, add, branch], "jump_slot_index": index, "dynamic_symbol_index": row["r_info_sym"],
            "library": version.name, "version": auxiliary.name, "gnu_version_index": version_index,
            "gnu_version_hash": auxiliary.entry.vna_hash, "dynamic_tags": tags}


def address_pair(elf, obj, linked, addresses):
    require(len(addresses) == 2, "Expected one page operand and one low-page operand")
    (page_site, page_word, page_ref, symbol), (low_site, low_word, low_ref, _) = addresses
    register = page_word & 31
    low_register = (low_word >> 5) & 31
    require(page_ref["r_info_type"] == 275 and low_ref["r_info_type"] in {277, 278, 286}
            and page_ref["r_info_sym"] == low_ref["r_info_sym"] and page_ref["r_addend"] == low_ref["r_addend"]
            and register < 31 and register == low_register, "Address pairing differs in symbol, addend or register")
    page_address = adrp_page(page_word, page_site)
    low_address = low_offset(low_word, low_ref["r_info_type"])
    target = page_address + low_address
    addend = page_ref["r_addend"]
    section_index = symbol["st_shndx"]
    if symbol.name == ".LC0":
        require(isinstance(section_index, int), "Expected a defined archive literal")
        section = obj.get_section(section_index)
        require(section.name == ".rodata.cst16" and symbol["st_info"]["type"] == "STT_NOTYPE"
                and low_ref["r_info_type"] == 286 and target % 8 == 0, "Unexpected literal source")
        offset = symbol["st_value"] + addend
        require(0 <= offset < offset + 8 <= section["sh_size"], "Archive literal is outside its section")
        data = file_span(elf, elf.get_section_by_name(".rodata"), target, 8)
        require(data == section.data()[offset:offset + 8], "Linked constant differs from the archive literal")
        fact = {"kind": "literal_bytes", "object_section": section.name, "object_offset": offset,
                "section": ".rodata", "bytes_hex": data.hex()}
    else:
        definitions = linked.get(symbol.name, [])
        require(len(definitions) == 1, "Expected one linked object definition")
        linked_index, definition = definitions[0]
        if isinstance(section_index, int):
            section_name = obj.get_section(section_index).name
            require(section_name == ".bss." + symbol.name and symbol["st_info"]["type"] == "STT_OBJECT",
                    "Unexpected defined archive data symbol")
        else:
            require(section_index == "SHN_UNDEF" and symbol["st_info"]["type"] == "STT_NOTYPE"
                    and symbol["st_info"]["bind"] == "STB_GLOBAL", "Unexpected archive data symbol reference")
            section_name = section_index
        require(definition["st_info"]["type"] == "STT_OBJECT" and addend == 0
                and symbol["st_info"]["bind"] == definition["st_info"]["bind"] == "STB_GLOBAL"
                and isinstance(definition["st_shndx"], int) and target == definition["st_value"],
                "Address does not match the linked object")
        target_section = elf.get_section(definition["st_shndx"])
        require(target_section.name == ".bss" and target_section["sh_type"] == "SHT_NOBITS"
                and target_section["sh_flags"] & 3 == 3 and target_section["sh_addr"] <= target
                < target + definition["st_size"] <= target_section["sh_addr"] + target_section["sh_size"],
                "Unexpected linked object section")
        require(any(segment["p_type"] == "PT_LOAD" and segment["p_flags"] & 2 and segment["p_vaddr"] <= target
                    and target + definition["st_size"] <= segment["p_vaddr"] + segment["p_memsz"]
                    for segment in elf.iter_segments()), "The linked object is outside writable load memory")
        fact = {"kind": "defined_object", "archive_symbol_section": section_name,
                "section": target_section.name, "symbol_address": definition["st_value"],
                "symbol_size": definition["st_size"], "archive_symbol_type": symbol["st_info"]["type"],
                "linked_symbol_index": linked_index}
    return {"symbol": symbol.name, "archive_symbol_index": page_ref["r_info_sym"], "addend": addend,
            "address": target, "page_operand": page_address, "low_operand": low_address,
            "sites": [page_site, low_site], **fact}


def named_symbols(elf, names):
    symbols = {}
    for index, symbol in enumerate(elf.get_section_by_name(".symtab").iter_symbols()):
        if symbol.name in names:
            symbols.setdefault(symbol.name, []).append((index, symbol))
    return symbols


def verify(area, rust_std, executable):
    evidence = area.parent
    runtime_area = evidence / "P0-05-edge-compiler-runtime"
    runtime = runpy.run_path(runtime_area / "verify-compiler-runtime.py")
    require({"pyelftools": elftools.__version__, "tomli": tomli.__version__} == runtime["TOOL_VERSIONS"],
            "Expected pyelftools 0.32 and Tomli 2.2.1")
    release = runpy.run_path(evidence / "P0-05-edge-rust-toolchain-notices" / "verify-rust-source.py")
    archive = runpy.run_path(evidence / "P0-05-edge-registry-notices" / "crate-notices.py")
    elf_tools = runpy.run_path(evidence / "P0-05-edge-v8-archive" / "compare-v8-code.py")
    prior = json.loads(release["read_pinned"](runtime_area / "verification.json.gz", RUNTIME_REPORT_SHA))
    functions = prior["functions"]
    payload, _ = runtime["standard_archive"](runtime_area, rust_std, release, archive)
    objects, _ = runtime["runtime_objects"](payload, set(functions), elf_tools)
    address_facts, call_facts = [], []
    word_count = 0
    stub_cache = {}
    with executable.open("rb") as stream:
        linked = elf_tools["load_executable"](stream)
        stream.seek(0)
        elf = ELFFile(stream)
        names = {relocation["symbol"] for row in functions.values() for relocation in row["changed_instruction_words"]
                 if relocation["type"] != 283 and relocation["symbol"] != ".LC0"}
        names.add("__init_cpu_features_constructor")
        symbols = named_symbols(elf, names)
        require(set(symbols) == names, "Linked object symbols are missing")
        for name, row in functions.items():
            member, member_offset, raw, obj, index, start, size = objects[name]
            base = row["linked_address"]
            require(linked.functions.get(name) == [(base, size)] and size == row["bytes"]
                    and member == row["archive_member"] and member_offset == row["archive_member_offset"]
                    and hashlib.sha256(raw).hexdigest() == row["member_sha256"], "The linked and archive functions differ")
            refs = object_relocations(obj, index, start, size)
            expected = {record["offset"]: record for record in row["changed_instruction_words"]}
            require(refs.keys() == expected.keys(), "The archive relocation coverage differs from the prior report")
            original = obj.get_section(index).data()[start:start + size]
            text_offset = base - linked.virtual_start
            shipped = linked.code[text_offset:text_offset + size]
            addresses = []
            for offset, (reference, operand) in sorted(refs.items()):
                record = expected[offset]
                first = int.from_bytes(original[offset:offset + 4], "little")
                last = int.from_bytes(shipped[offset:offset + 4], "little")
                kind = reference["r_info_type"]
                require((first, last, kind, operand.name, reference["r_addend"]) ==
                        (record["archive_word"], record["linked_word"], record["type"], record["symbol"], record["addend"]),
                        "The relocation does not reproduce its recorded operand and words")
                place = base + offset
                word_count += 1
                if kind == 283:
                    target = branch_target(last, place)
                    require(reference["r_addend"] == 0, "Unexpected call addend")
                    if operand.name == "getauxval":
                        require(operand["st_shndx"] == "SHN_UNDEF", "Expected the archive getauxval import")
                        if target not in stub_cache:
                            stub_cache[target] = getauxval_stub(elf, target)
                        fact = stub_cache[target]
                    else:
                        match = objects["__init_cpu_features_constructor"]
                        require(operand.name == "" and operand["st_info"]["type"] == "STT_SECTION"
                                and operand["st_info"]["bind"] == "STB_LOCAL"
                                and member == match[0] and operand["st_shndx"] == match[4]
                                and operand["st_value"] == match[5]
                                and target == functions["__init_cpu_features_constructor"]["linked_address"],
                                "The local section-symbol call does not reach its linked constructor")
                        definitions = symbols["__init_cpu_features_constructor"]
                        require(len(definitions) == 1, "Expected one linked constructor definition")
                        linked_index, definition = definitions[0]
                        require(definition["st_info"]["bind"] == "STB_LOCAL" and definition["st_info"]["type"] == "STT_FUNC"
                                and definition["st_shndx"] == elf.get_section_index(".text")
                                and definition["st_value"] == target and definition["st_size"] == match[6],
                                "The constructor lacks its exact linked local definition")
                        fact = {"kind": "local_function", "symbol": "__init_cpu_features_constructor", "address": target,
                                "archive_section": obj.get_section(operand["st_shndx"]).name,
                                "linked_symbol_index": linked_index}
                    call_facts.append({"function": name, "site": place, "branch_displacement": target - place,
                                       "archive_symbol_index": reference["r_info_sym"], **fact})
                else:
                    addresses.append((place, last, reference, operand))
            if addresses:
                facts = address_pair(elf, obj, symbols, addresses)
                address_facts.append({"function": name, **facts})
    require(word_count == 14 and len(address_facts) == 5 and len(call_facts) == 4, "Incomplete relocation target inventory")
    return {"executable_sha256": elf_tools["EXECUTABLE_SHA"], "prior_report_sha256": RUNTIME_REPORT_SHA,
            "rlib_sha256": runtime["RLIB_SHA"], "decoded_relocation_words": word_count,
            "address_pairs": address_facts, "calls": call_facts, "historical_build_invocation_verified": False,
            "complete_image_attribution": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rust-std", type=Path, required=True)
    parser.add_argument("--executable", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(Path(__file__).resolve().parent, args.rust_std, args.executable)
    except (KeyError, OSError, ValueError, EOFError, tarfile.TarError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
