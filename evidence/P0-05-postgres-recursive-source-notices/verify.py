"""Reconstruct pinned recursive Nix trees and retain their upstream notices."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import struct
import tarfile
import tempfile


SOURCE_REPORT = "36478a5c145675f46a89ca74a64dd26d11a29367414bc33393afe9aca616fff1"
COORD_TOOL = "0b11aba262c2d22250a6e13e4c7556c64d0e0cd602803092ad62d0f41af381a0"
NOTICE_TOOL = "ad54cb3c13a17acbc4c6be5cae9e3d29bb1711a8cac21a6bdc0da9e7845f10d8"
DOWNLOADS = "62dbdc55b00eff30f5139729ee4d6ef7cbadd81f4b896134d90842c1d06d213f"
RECOVERY = "5cf3608db3fe81ab59a1e1267b9f63d7f25c4232cd26382e68252a83ace2dbb2"
POST_FETCH = "757b457002f681dd7f97ad0223ec904cf736cd669699f746ba5440d5e4796459"
SAFEUPDATE = "z7c2kqbk0jk2f1hknycri991q5zpbv8a"
PLAN_FILTER = "vv4rh3qapqasiki1gbg1aaywxw1p9s5w"
PLAN_FILTER_URL = "https://github.com/pgexperts/pg_plan_filter/archive/5081a7b5cb890876e67d8e7486b6a64c38c9a492.tar.gz"
PGTAP_NOTICE = "e8477c23e6a4addfd955ed5cf959da217bd29ebff1b030831ac9f23efaba802c"
PGTAP_README = {"1.3.1": "167e1ae93ab05bfc1ae3e69d5b5026e3aea1f8495ae9fd55c5b5dab5830d01af",
                "1.3.3": "25a522869d0c804baadae2f645124596763d444489582721d34140ecb2e48f73"}
ROOT = ("nix", "store", "source")
NIX32 = "0123456789abcdfghijklmnpqrsvwxyz"
MAX_SOURCE_DEPTH = 128


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_reviewed(path, digest):
    code = path.read_bytes()
    require(sha256(code).hexdigest() == digest, "Changed reviewed evidence tool")
    result = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(code, str(path), "exec"), result)
    return result


def identity(path):
    match = re.fullmatch(r"/nix/store/([0-9abcdfghijklmnpqrsvwxyz]{32})-[A-Za-z0-9+._?=-]+", path)
    require(match is not None, "Invalid recursive store path")
    return match[1]


def recipe_groups(report, derivations, coord, reader):
    groups = {}
    owner_ids = set()
    paths = set()
    for identifier, owner in report["owners"].items():
        for source in owner["sources"]:
            if source.get("hash_mode") != "recursive":
                continue
            require(source["state"] == "fixed_source_coordinates" and owner["id"] == identifier
                    and identifier not in owner_ids and owner["store_path"] not in paths,
                    "Missing or repeated recursive owner identity")
            owner_ids.add(identifier)
            paths.add(owner["store_path"])
            drv = derivations[source["deriver"]]
            outputs, _, env, platform = coord["parse_recipe"](drv, reader)
            attrs = coord["attributes"](env)
            require(sha256(drv).hexdigest() == source["deriver_sha256"] and platform == "aarch64-linux"
                    and outputs == {"out": [source["path"], "r:sha256", source["sha256"]]}
                    and all(source.get(field) == value for field, value in coord["fixed_source"](outputs["out"], env).items())
                    and source["output"] == "out" and attrs["urls"] == source["urls"]
                    and attrs["rev"] == source["revision"] and len(source["urls"]) == 1
                    and attrs["extension"] == "tar.gz" and attrs["stripRoot"] is True
                    and attrs["downloadToTemp"] is True and attrs["executable"] is False and attrs["patches"] == []
                    and sha256(attrs["postFetch"].encode()).hexdigest() == POST_FETCH == source["post_fetch_sha256"]
                    and all(key not in attrs for key in ("preUnpack", "postUnpack", "extraPostFetch", "unpackPhase", "fetchSubmodules", "forceGit")),
                    "Unsupported or changed recursive source recipe")
            key = identity(source["path"])
            require(key not in groups, "Repeated recursive source archive identity")
            groups[key] = {"source": source, "owner": {field: owner[field] for field in ("id", "name", "version", "store_path", "licenses")}}
    require(len(groups) == 28 and len({entry["source"]["sha256"] for entry in groups.values()}) == 28,
            "Recursive source inventory differs")
    return groups


def checked_downloads(data, groups):
    rows = {identity(row["store_path"]): row for row in data["downloads"]}
    require(data["source_report_sha256"] == SOURCE_REPORT and len(rows) == len(data["downloads"]) == 28
            and rows.keys() == groups.keys(), "Recursive download inventory differs")
    for key, row in rows.items():
        source = groups[key]["source"]
        status = row["status"]
        require(row["store_path"] == source["path"] and row["deriver"] == source["deriver"]
                and row["nar_sha256"] == source["sha256"] and [row["url"]] == source["urls"]
                and type(row["exit"]) is int and 0 <= row["exit"] <= 255
                and (status is None or type(status) is int and (status == 0 or 100 <= status <= 599)),
                "Recursive download scope differs")
        if row["exit"] == 0:
            require(row["status"] == 200 and re.fullmatch(r"[0-9a-f]{64}", row["archive_sha256"])
                    and type(row["archive_bytes"]) is int and row["archive_bytes"] > 0, "Invalid successful source observation")
        else:
            require("archive_sha256" not in row and "archive_bytes" not in row,
                    "Failed download has archive claims")
    return rows


def verified_snapshot(path, digest, size, tools, target):
    with path.open("rb") as source:
        require(tools["read_digest"](source, target) == digest and target.tell() == size,
                "Source transport snapshot hash or size differs")
    target.seek(0)


def source_tree(tree, tools):
    prefixes = set()
    entries = {}
    represented_root = False
    for member in tree:
        name = tools["path_parts"](member.name)
        if not name:
            require(not represented_root and member.isdir(), "Invalid initial archive root entry")
            represented_root = True
            continue
        require(len(name) - 1 < MAX_SOURCE_DEPTH, "Source archive tree depth unsupported")
        prefixes.add(name[0])
        path = ROOT + name[1:]
        require(path not in entries and (member.isdir() or member.issym() or member.isfile() and member.sparse is None),
                "Unsupported or repeated source tree entry")
        if member.issym():
            require(member.linkname and "\0" not in member.linkname, "Invalid source symlink target")
        entries[path] = member
    require(len(prefixes) == 1 and ROOT in entries and entries[ROOT].isdir(), "Expected one release directory to strip")
    paths = tools["child_index"](entries)
    return entries, next(iter(prefixes)), tools["nar_hash"](ROOT, entries, paths, tree)


def inline_pgtap(tree, entries, root, owner):
    source = ROOT + ("README.md",)
    require(source in entries and entries[source].isfile() and entries[source].sparse is None, "pgTAP README missing")
    with tree.extractfile(entries[source]) as file:
        content = file.read()
    digest = sha256(content).hexdigest()
    require(digest == PGTAP_README[owner["version"]], "Changed pgTAP README source")
    lines = content.splitlines(keepends=True)
    excerpt = b"".join(lines[93:113])
    require(len(lines) == 113 and sha256(excerpt).hexdigest() == PGTAP_NOTICE, "Changed pgTAP copyright section")
    return root + "/README.md.license", excerpt, {"path": root + "/README.md", "kind": "verbatim_lines",
                                                    "source_sha256": digest, "lines": [94, 113]}


def replay_tar(path, acquisition, expected, owner, tools, notices):
    with tempfile.TemporaryFile() as snapshot, tempfile.TemporaryFile() as expanded:
        verified_snapshot(path, acquisition["body_sha256"], acquisition["body_bytes"], tools, snapshot)
        try:
            require(snapshot.read(2) == b"\x1f\x8b", "Expected a gzip release archive")
            snapshot.seek(0)
            notices["expand_streams"](snapshot, expanded, "gzip")
            expanded.seek(0)
            with tarfile.open(fileobj=expanded, mode="r:") as archive:
                entries, root, nar = source_tree(archive, tools)
                selected, skipped = notices["candidate_notices"](archive, tools["path_parts"])
                if nar["hash"] != "sha256:" + expected:
                    return {"state": "nar_digest_mismatch", "actual_nar": nar}, {}, {}
                metadata = {name: {"path": name, "kind": "whole_file"} for name in selected}
                if owner["name"] == "pgtap":
                    name, excerpt, description = inline_pgtap(archive, entries, root, owner)
                    require(name not in selected, "pgTAP notice output path collides")
                    selected[name], metadata[name] = excerpt, description
                return {"state": "source_tree_verified", "actual_nar": nar, "archive_root": root, "skipped": skipped}, selected, metadata
        except (tarfile.TarError, ValueError, UnicodeError):
            return {"state": "source_archive_scope_unavailable"}, {}, {}


class NarReader:
    def __init__(self, data):
        self.stream = BytesIO(data)
        self.limit = len(data)
        self.files = {}

    def field(self):
        header = self.stream.read(8)
        require(len(header) == 8, "Incomplete Nix archive length")
        size = struct.unpack("<Q", header)[0]
        padding = -size % 8
        require(self.stream.tell() + size + padding <= self.limit, "Nix archive field exceeds its bounds")
        value = self.stream.read(size)
        require(self.stream.read(padding) == bytes(padding), "Nix archive has nonzero field padding")
        return value

    def expect(self, token):
        require(self.field() == token, "Unexpected Nix archive token")

    def node(self, path):
        require(len(path) < MAX_SOURCE_DEPTH, "Nix archive tree depth unsupported")
        self.expect(b"(")
        self.expect(b"type")
        kind = self.field()
        require(path or kind == b"directory", "Expected a directory source tree")
        if kind == b"directory":
            previous = b""
            token = self.field()
            while token == b"entry":
                self.expect(b"(")
                self.expect(b"name")
                name = self.field()
                require(name > previous and name not in (b".", b"..") and b"/" not in name and b"\0" not in name,
                        "Invalid or unsorted Nix archive entry")
                self.expect(b"node")
                self.node(path + (name.decode("utf-8", "surrogateescape"),))
                self.expect(b")")
                previous = name
                token = self.field()
            require(token == b")", "Unterminated Nix archive directory")
            return
        if kind == b"regular":
            token = self.field()
            if token == b"executable":
                self.expect(b"")
                token = self.field()
            require(token == b"contents", "Nix archive regular file has no contents")
            self.files[path] = self.field()
        else:
            require(kind == b"symlink", "Unsupported Nix archive node")
            self.expect(b"target")
            target = self.field()
            require(target and b"\0" not in target, "Invalid Nix archive symlink target")
        self.expect(b")")

    def read(self):
        self.expect(b"nix-archive-1")
        self.node(())
        require(self.stream.tell() == self.limit, "Trailing data after Nix archive")
        return self.files


def nix_hash(hex_digest):
    raw = bytes.fromhex(hex_digest)
    number = int.from_bytes(raw, "little")
    return "sha256:" + "".join(NIX32[(number >> (i * 5)) & 31] for i in reversed(range((len(raw) * 8 + 4) // 5)))


def cached_tree(path, recovery, evidence, expected, tools, notices):
    acquisition = recovery["retrieval"]
    raw_info = gzip.decompress((evidence / "safeupdate.narinfo.gz").read_bytes())
    require(len(raw_info) == recovery["body_bytes"] and sha256(raw_info).hexdigest() == recovery["body_sha256"],
            "Nix cache metadata bytes differ")
    lines = [line.split(": ", 1) for line in raw_info.decode("ascii").splitlines()]
    info = dict(lines)
    file_hash = nix_hash(acquisition["body_sha256"])
    nar_hash = nix_hash(expected)
    relative_object = f"nar/{file_hash.removeprefix('sha256:')}.nar.xz"
    require(len(info) == len(lines) and info["StorePath"] == recovery["path"] and info["Compression"] == "xz"
            and info["URL"] == relative_object and "https://cache.nixos.org/" + relative_object == acquisition["url"]
            and info["FileHash"] == file_hash and info["FileSize"] == str(acquisition["body_bytes"])
            and info["NarHash"] == nar_hash and info["CA"] == "fixed:r:" + nar_hash and info["References"] == ""
            and re.fullmatch(r"[0-9abcdfghijklmnpqrsvwxyz]{32}-source\.drv", info["Deriver"]),
            "Nix cache descriptor differs from the frozen source")
    with tempfile.TemporaryFile() as snapshot:
        verified_snapshot(path, acquisition["body_sha256"], acquisition["body_bytes"], tools, snapshot)
        require(snapshot.read(6) == b"\xfd7zXZ\x00", "Expected an XZ cache object")
        snapshot.seek(0)
        expanded = BytesIO()
        notices["expand_streams"](snapshot, expanded, "xz")
    raw = expanded.getvalue()
    require(info["NarSize"] == str(len(raw)) and sha256(raw).hexdigest() == expected,
            "Cached Nix archive size or fixed recursive digest differs")
    selected, metadata, claims = {}, {}, {}
    for parts, content in sorted(NarReader(raw).read().items()):
        if not (len(parts) == 1 or len(parts) == 2 and parts[0].lower() in notices["NOTICE_DIRECTORIES"]):
            continue
        if not content or not notices["NOTICE_NAME"].fullmatch(parts[-1]):
            continue
        notices["claim_output_path"](parts, claims)
        name = "/".join(parts)
        selected[name] = content
        metadata[name] = {"path": name, "kind": "whole_file"}
    return {"state": "source_tree_verified", "actual_nar": {"hash": "sha256:" + expected, "size": len(raw)},
            "cache_deriver": "/nix/store/" + info["Deriver"]}, selected, metadata


def check_recoveries(recovery, downloads):
    require(set(recovery) == {PLAN_FILTER, SAFEUPDATE}, "Recovery scope differs")
    for key, row in recovery.items():
        initial = downloads[key]
        acquisition = row["retrieval"]
        require(initial["exit"] == 56 and initial["status"] == 404 and row["deriver"] == initial["deriver"]
                and row["path"] == initial["store_path"] and row["narinfo_url"] == f"https://cache.nixos.org/{key}.narinfo"
                and all(type(observation[field]) is int for observation in (row, acquisition) for field in ("exit", "status"))
                and acquisition["exit"] == 0 and acquisition["status"] == 200 and type(acquisition["body_bytes"]) is int
                and acquisition["body_bytes"] > 0 and re.fullmatch(r"[0-9a-f]{64}", acquisition["body_sha256"]),
                "Recovery record is inconsistent with the original request")
    plan = recovery[PLAN_FILTER]
    cache = recovery[SAFEUPDATE]
    require(plan["exit"] == 56 and plan["status"] == 404 and "body_bytes" not in plan and "body_sha256" not in plan
            and plan["retrieval"]["method"] == "publisher_renamed_archive"
            and plan["retrieval"]["url"] == PLAN_FILTER_URL and cache["exit"] == 0 and cache["status"] == 200
            and type(cache["body_bytes"]) is int and cache["body_bytes"] > 0 and re.fullmatch(r"[0-9a-f]{64}", cache["body_sha256"])
            and cache["retrieval"]["method"] == "nixos_cached_nar"
            and re.fullmatch(r"https://cache\.nixos\.org/nar/[0-9abcdfghijklmnpqrsvwxyz]{52}\.nar\.xz", cache["retrieval"]["url"]),
            "Unapproved source recovery observation")


def collect(image, archive_cache, evidence):
    parent = evidence.parent
    coord = load_reviewed(parent / "P0-05-postgres-nix-source-coordinates" / "verify.py", COORD_TOOL)
    notices = load_reviewed(parent / "P0-05-postgres-flat-source-notices" / "verify.py", NOTICE_TOOL)
    tools = load_reviewed(parent / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = load_reviewed(parent / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    closure = parent / "P0-05-postgres-nix-closure"
    binding = tools["locked_json"](closure / "binding.json", tools["BINDING"])
    _, derivations, _ = coord["read_image"](image, binding, tools)
    raw = gzip.decompress((parent / "P0-05-postgres-nix-source-coordinates" / "verification.json.gz").read_bytes())
    require(sha256(raw).hexdigest() == SOURCE_REPORT, "Recursive coordinates changed")
    groups = recipe_groups(json.loads(raw), derivations, coord, reader)
    attempts = checked_downloads(tools["locked_json"](evidence / "download-attempts.json", DOWNLOADS), groups)
    recovery = tools["locked_json"](evidence / "recovery-observations.json", RECOVERY)
    check_recoveries(recovery, attempts)
    packages = {}
    files = {}
    for key, group in sorted(groups.items()):
        source = group["source"]
        initial = attempts[key]
        row = packages[key] = {**group, "original_download": initial, "notices": []}
        if key in recovery:
            row["recovery"] = recovery[key]
        if key == SAFEUPDATE:
            outcome, selected, metadata = cached_tree(archive_cache / "safeupdate-source.nar.xz", recovery[key], evidence,
                                                       source["sha256"], tools, notices)
        elif initial["exit"] == 0 or key == PLAN_FILTER:
            acquisition = recovery[key]["retrieval"] if key == PLAN_FILTER else {
                "body_sha256": initial["archive_sha256"], "body_bytes": initial["archive_bytes"]}
            outcome, selected, metadata = replay_tar(archive_cache / "archives" / key, acquisition, source["sha256"],
                                                      group["owner"], tools, notices)
        else:
            row["state"] = "source_download_unavailable"
            continue
        row.update(outcome)
        claims = {}
        for name, content in sorted(selected.items()):
            notices["claim_output_path"](tuple(name.split("/")), claims)
            artifact = source["sha256"] + "/" + name
            files[artifact] = content
            row["notices"].append({**metadata[name], "artifact_path": artifact, "size": len(content),
                                   "sha256": sha256(content).hexdigest()})
    archive = notices["encode_collection"](files)
    report = {"source_report_sha256": SOURCE_REPORT, "download_attempts_sha256": DOWNLOADS,
              "image_sha256": tools["ARCHIVE_HASH"], "recovery_sha256": RECOVERY, "post_fetch_sha256": POST_FETCH,
              "source_count": len(groups), "verified_source_trees": sum(row["state"] == "source_tree_verified" for row in packages.values()),
              "notice_count": len(files), "notice_archive_sha256": sha256(archive).hexdigest(), "sources": packages}
    return report, archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--source-cache", type=Path, required=True)
    parser.add_argument("--notices", type=Path, required=True)
    args = parser.parse_args()
    try:
        report, archive = collect(args.image, args.source_cache, Path(__file__).resolve().parent)
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(archive)
            pending.flush()
            os.link(pending.name, args.notices)
        print(json.dumps(report, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, SyntaxError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
