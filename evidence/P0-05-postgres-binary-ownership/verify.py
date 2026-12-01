"""Map generic PostgreSQL ELF scan records to exact Nix outputs."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct
import tarfile
import tempfile
from urllib.parse import parse_qs, urlsplit


TOOL_SHA = "ac1da667e6b06ede063b16c1b406ee037aa93f7b8f9f3ad620fe95801978a4a2"
SYFT_SHA = "b00f181705dc288c3e63fdfd5d53021a092a102043fa6254725012b3d4ba9086"
SCANNER_SHA = "8ef627dba2cb57a04b3a7a6aeee568f4d46249e4dc5026bde41df3c39e5614fa"
NAR_SHA = "87e578cc786cf12ce4ed6a96bc5386e47726196a399522e69d18919f768f08ad"
LAYER = "sha256:4bc8eb6830337113c5c5105c32e55d9133b2956e53ba6972b6c8b469fefb5e5b"
DIFF_ID = "sha256:39fbae7f30f264f0d330cf9c12184cfdafb73ea1bd2704881ac2d4f0c66a5196"
NIX_DATABASE = ("nix", "var", "nix", "db", "db.sqlite")
ALIASES = {("bash", "5.2.26"): ("bash", "5.2p26"), ("krb5", "1.21.2"): ("libkrb5", "1.21.2")}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def absolute_parts(path, path_parts):
    parts = path_parts(path.removeprefix("/"))
    require(path == "/" + "/".join(parts), "Noncanonical absolute image path")
    return parts


def identity(row):
    return {key: row[key] for key in ("id", "name", "version", "type", "purl", "licenses")}


def scanner_paths(raw, normal, index, nar, tools):
    raw_rows = {row["id"]: row for row in raw["artifacts"]}
    normal_rows = {row["id"]: row for row in normal}
    require(len(raw_rows) == len(raw["artifacts"]) == len(normal_rows) == len(normal) == 326
            and raw_rows.keys() == normal_rows.keys(), "Original scanner row inventory changed")
    require(nar["archive_sha256"] == tools["ARCHIVE_HASH"] and nar["manifest"] == tools["MANIFEST"]
            and nar["config"] == tools["CONFIG"] and nar["verified_layers"] == 29,
            "NAR evidence describes another image")
    path_parts = tools["path_parts"]
    database_path = "/" + "/".join(NIX_DATABASE)
    primary_location = {"path": database_path, "accessPath": database_path, "layerID": DIFF_ID,
                        "annotations": {"evidence": "primary"}}
    changes = [absolute_parts(change["path"], path_parts) for change in nar["store_additions"]]
    records = {}
    row_count = 0
    owners = set()
    for row in normal:
        if row["type"] != "binary":
            continue
        row_count += 1
        binary = raw_rows[row["id"]]
        require(identity(binary) == identity(row), "Generic scanner row differs")
        require(row["purl"] == f'pkg:generic/{row["name"]}@{row["version"]}', "Unexpected generic package URL")
        observed = (row["name"], row["version"])
        classifier = "krb5-library" if row["name"] == "krb5" else f'{row["name"]}-binary'
        matches = binary["metadata"]["matches"]
        require([match["location"] for match in matches] == binary["locations"]
                and all(match["classifier"] == classifier for match in matches), "Binary classifier witnesses differ")
        for location in binary["locations"]:
            path = absolute_parts(location["path"], path_parts)
            require(len(path) > 3 and path[:2] == tools["STORE"] and path not in records
                    and location["accessPath"] == location["path"] and location["layerID"] == DIFF_ID
                    and location["annotations"]["evidence"] == "primary", "Invalid or duplicated scanner binary location")
            require(not any(path[:len(change)] == change or change[:len(path)] == path for change in changes),
                    "A post-copy image entry affects a binary path")
            store_path = "/" + "/".join(path[:3])
            registered = index[store_path]
            owner_id = registered["scanner_row"]["id"]
            owner = normal_rows[owner_id]
            raw_owner = raw_rows[owner_id]
            owner_metadata = raw_owner["metadata"]
            expected_name, expected_version = ALIASES.get(observed, observed)
            owner_purl = urlsplit(owner["purl"])
            owner_locations = [entry for entry in raw_owner["locations"] if entry["path"] == store_path]
            primary_locations = [entry for entry in raw_owner["locations"] if entry["annotations"]["evidence"] == "primary"]
            qualifiers = {"outputhash": [registered["nar_hash"]]}
            if "output" in owner_metadata:
                qualifiers["output"] = [owner_metadata["output"]]
            if registered["deriver"]:
                qualifiers["drvpath"] = [registered["deriver"].rsplit("/", 1)[-1]]
            require(owner_id not in owners and identity(owner) == identity(raw_owner) and owner["type"] == "nix"
                    and owner["name"] == registered["scanner_row"]["name"] == expected_name
                    and owner["version"] == registered["scanner_row"]["version"] == expected_version
                    and owner_metadata["path"] == store_path
                    and owner_metadata["outputHash"] == registered["nar_hash"]
                    and owner_purl.scheme == "pkg" and not owner_purl.netloc and not owner_purl.fragment
                    and owner_purl.path == f"nix/{expected_name}@{expected_version}"
                    and parse_qs(owner_purl.query, strict_parsing=True, keep_blank_values=True) == qualifiers
                    and primary_locations == [primary_location]
                    and len(owner_locations) == 1 and owner_locations[0]["accessPath"] == store_path
                    and owner_locations[0]["annotations"]["evidence"] == "supporting",
                    "Generic binary has an incompatible Nix scanner owner")
            owned_nar = nar["paths"][store_path]
            pinned_nar = {"hash": registered["nar_hash"], "size": registered["nar_size"]}
            require(registered["active_profile"] is owned_nar["active_profile"] is True
                    and owned_nar["registered"] == owned_nar["initial"] == pinned_nar,
                    "Binary owner does not match its registered NAR")
            owner_changes = [change for change in changes if change[:3] == path[:3]]
            require(bool(owner_changes) == (owned_nar["final"] != pinned_nar), "Unaccounted binary owner change")
            owners.add(owner_id)
            records[path] = {"scanner": identity(row), "classifier": classifier, "owner": identity(owner), "owner_store_path": store_path,
                             "initial_nar": owned_nar["initial"], "final_nar": owned_nar["final"],
                             "scanner_name_and_version_match_owner": observed == (expected_name, expected_version),
                             "other_owner_tree_changes": ["/" + "/".join(change) for change in owner_changes]}
    require(row_count == 7 and len(records) == len(owners) == 8
            and len({row["scanner"]["id"] for row in records.values()}) == 7,
            "Expected seven generic rows with eight distinct Nix file and owner paths")
    return records


def file_record(data):
    require(len(data) >= 64 and data[:7] == b"\x7fELF\x02\x01\x01", "Expected a 64-bit little-endian ELF")
    file_type, machine, version = struct.unpack_from("<HHI", data, 16)
    require(file_type in (2, 3) and machine == 183 and version == 1, "Unexpected ELF platform, kind or version")
    program_offset = struct.unpack_from("<Q", data, 32)[0]
    header_size, entry_size, entry_count = struct.unpack_from("<HHH", data, 52)
    require(header_size == 64 and 64 <= program_offset and entry_size == 56 and 0 < entry_count < 65535
            and program_offset + entry_count * entry_size <= len(data), "ELF program header table is invalid")
    executable_segments = 0
    for offset in range(program_offset, program_offset + entry_count * entry_size, entry_size):
        kind, flags, file_offset, address, _, file_size, memory_size, align = struct.unpack_from("<IIQQQQQQ", data, offset)
        if kind != 1:
            continue
        require(file_size <= memory_size and file_offset + file_size <= len(data)
                and (align <= 1 or (align & (align - 1) == 0 and (file_offset - address) % align == 0)),
                "ELF load segment exceeds file, memory or alignment bounds")
        if flags & 1 and file_size:
            executable_segments += 1
    require(executable_segments > 0, "ELF has no file-backed executable load segment")
    return {"sha256": sha256(data).hexdigest(), "size": len(data), "elf_machine": machine, "elf_type": file_type,
            "executable_load_segments": executable_segments}


def extract_files(archive_path, needles, database, tools):
    with tempfile.TemporaryFile() as snapshot, tempfile.TemporaryFile() as raw_layer:
        with archive_path.open("rb") as source:
            require(tools["read_digest"](source, snapshot) == tools["ARCHIVE_HASH"], "Unexpected PostgreSQL archive bytes")
        snapshot.seek(0)
        with tarfile.open(fileobj=snapshot, mode="r:") as image:
            layers = tools["read_oci"](image)
            with tools["open_regular"](image, tools["blob_name"](tools["CONFIG"])) as config_file:
                diff_ids = json.load(config_file)["rootfs"]["diff_ids"]
            layer_index = tools["NIX_LAYER"] - 1
            layer = layers[layer_index]
            require(len(diff_ids) == len(layers) and diff_ids[layer_index] == DIFF_ID
                    and layer["digest"] == LAYER and layer["mediaType"] == "application/vnd.oci.image.layer.v1.tar+gzip",
                    "Selected Nix image layer differs")
            name = tools["blob_name"](LAYER)
            require(image.getmember(name).size == layer["size"], "Nix layer size differs")
            with tools["open_regular"](image, name) as packed:
                require("sha256:" + tools["read_digest"](packed) == LAYER, "Nix layer digest differs")
                packed.seek(0)
                with gzip.GzipFile(fileobj=packed) as source:
                    require("sha256:" + tools["read_digest"](source, raw_layer) == DIFF_ID, "Nix layer DiffID differs")
        raw_layer.seek(0)
        with tarfile.open(fileobj=raw_layer, mode="r:") as tree:
            entries = tools["store_members"](tree)
            tools["child_index"](entries)
            bind_database(tree, database, tools)
            return verify_files(tree, entries, needles)


def bind_database(tree, database, tools):
    members = [member for member in tree.getmembers() if tools["path_parts"](member.name) == NIX_DATABASE]
    require(len(members) == 1 and members[0].isfile() and members[0].sparse is None
            and members[0].size == database["size"], "Nix scanner database member differs")
    with tree.extractfile(members[0]) as contents:
        require(tools["read_digest"](contents) == database["sha256"], "Nix scanner database digest differs")


def verify_files(tree, entries, needles):
    files = {}
    for path in needles:
        member = entries[path]
        require(member.isfile() and member.sparse is None and member.mode == 0o555 and 0 < member.size <= 64 * 1024 * 1024,
                "Binary path is not an ordinary image file")
        with tree.extractfile(member) as source:
            data = source.read()
        require(len(data) == member.size, "Incomplete image binary")
        files[path] = {"mode": "0555", **file_record(data)}
    return files


def verify(archive, scanner_syft, evidence):
    tool = evidence / "P0-05-postgres-nar-content" / "verify.py"
    source = tool.read_bytes()
    require(sha256(source).hexdigest() == TOOL_SHA, "Changed reviewed OCI/NAR tool")
    tools = {"__name__": "p0_reviewed_nar", "__file__": str(tool)}
    exec(compile(source, str(tool), "exec"), tools)
    raw = tools["locked_json"](scanner_syft, SYFT_SHA)
    normal = tools["locked_json"](evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", SCANNER_SHA)
    closure = evidence / "P0-05-postgres-nix-closure"
    index = tools["locked_json"](closure / "store-index.json", tools["STORE_INDEX"])
    binding = tools["locked_json"](closure / "binding.json", tools["BINDING"])
    databases = [row for row in binding["image_evidence_members"]
                 if row["path"] == "/".join(NIX_DATABASE) and row["layer"] == tools["NIX_LAYER"]]
    require(len(databases) == 1 and databases[0]["kind"] == "0", "Nix database baseline binding differs")
    nar = gzip.decompress((tool.parent / "verification.json.gz").read_bytes())
    require(sha256(nar).hexdigest() == NAR_SHA, "Changed reviewed NAR replay report")
    reconciled = scanner_paths(raw, normal, index, json.loads(nar), tools)
    files = extract_files(archive, reconciled, databases[0], tools)
    return {"archive_sha256": tools["ARCHIVE_HASH"], "manifest": tools["MANIFEST"], "config": tools["CONFIG"],
            "image_layer": LAYER, "diff_id": DIFF_ID, "raw_syft_sha256": SYFT_SHA, "nar_report_sha256": NAR_SHA,
            "nix_scanner_database": databases[0], "generic_rows": 7, "nix_owner_rows": 8, "elf_paths": 8,
            "files": {"/" + "/".join(path): {**row, **files[path]} for path, row in reconciled.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--syft", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify(args.archive, args.syft, Path(__file__).resolve().parents[1])
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, KeyError, ValueError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
