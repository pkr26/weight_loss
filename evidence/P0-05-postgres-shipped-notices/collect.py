"""Retain scoped PostgreSQL image notice evidence from verified Nix outputs."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import tarfile
import tempfile
from urllib.parse import parse_qs, urlsplit


CANDIDATES_SHA = "b8ff78c71edbe0addd7d217f52c0e473ffaa18577800ab0ffee651f28d37ba47"
SCANNER_SHA = "8ef627dba2cb57a04b3a7a6aeee568f4d46249e4dc5026bde41df3c39e5614fa"
NAR_REPORT_SHA = "87e578cc786cf12ce4ed6a96bc5386e47726196a399522e69d18919f768f08ad"
NAR_TOOL_SHA = "ac1da667e6b06ede063b16c1b406ee037aa93f7b8f9f3ad620fe95801978a4a2"
STORE_LAYER = "sha256:4bc8eb6830337113c5c5105c32e55d9133b2956e53ba6972b6c8b469fefb5e5b"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def select_notices(candidates, scanner_rows, nar_report, tools):
    require(candidates["source_layer"] == STORE_LAYER, "Unpinned notice layer")
    require(nar_report["archive_sha256"] == tools["ARCHIVE_HASH"] and nar_report["manifest"] == tools["MANIFEST"]
            and nar_report["config"] == tools["CONFIG"] and nar_report["verified_layers"] == 29,
            "NAR report has a different image identity")
    packages = {row["id"]: row for row in scanner_rows}
    require(len(packages) == len(scanner_rows) == 326, "Scanner row inventory mismatch")
    nix_rows = [row for row in scanner_rows if row["type"] == "nix"]
    require(len(nix_rows) == 274, "Nix scanner scope mismatch")

    selected = {}
    for notice in candidates["rows"]:
        path = tools["path_parts"](notice["path"].removeprefix("/"))
        name = "/".join(path)
        owner = "/" + "/".join(path[:3])
        require(notice["path"] == "/" + name and len(path) > 3 and path[:2] == tools["STORE"]
                and owner == notice["store_path"] and name not in selected,
                "Notice path is duplicate, ambiguous or outside its registered output")
        nar_path = nar_report["paths"][owner]
        require(nar_path["active_profile"] is True and notice["active_profile"] is True
                and nar_path["registered"] == nar_path["initial"] == nar_path["final"],
                "Registered notice output differs from the shipped output")
        package = packages[notice["scanner_row"]]
        purl = urlsplit(package["purl"])
        query = parse_qs(purl.query, strict_parsing=True)
        require(package["type"] == "nix" and purl.scheme == "pkg"
                and purl.path == f'nix/{package["name"]}@{package["version"]}'
                and path[2][33:] == f'{package["name"]}-{package["version"]}'
                and path[2][32] == "-"
                and query.get("outputhash") == [nar_path["final"]["hash"]],
                "Scanner package does not describe the registered output")
        selected[name] = {"sha256": notice["sha256"], "size": notice["size"], "store_path": owner,
                          "image_nar": nar_path["final"],
                          "scanner": {key: package[key] for key in ("id", "name", "version", "purl", "licenses")}}

    require(len(selected) == candidates["notice_candidates"] == 13
            and len({row["store_path"] for row in selected.values()}) == 7
            and len({row["scanner"]["id"] for row in selected.values()}) == 7,
            "Expected 13 notice files across seven distinct Nix outputs and scanner packages")
    return selected


def collect_layer(layer, selected, path_parts):
    contents = {}
    for member in layer:
        name = "/".join(path_parts(member.name))
        if name not in selected:
            continue
        expected = selected[name]
        require(name not in contents and member.isfile() and member.sparse is None and member.size == expected["size"],
                f"Duplicate notice, unsupported file entry or size mismatch for {name}")
        with layer.extractfile(member) as source:
            body = source.read()
        require(len(body) == expected["size"] and sha256(body).hexdigest() == expected["sha256"],
                f"Notice content mismatch for {name}")
        contents[name] = body
    require(contents.keys() == selected.keys(), "Selected notice missing from the pinned layer")
    return contents


def read_image(archive_path, selected, tools):
    with tempfile.TemporaryFile() as snapshot:
        with archive_path.open("rb") as source:
            require(tools["read_digest"](source, snapshot) == tools["ARCHIVE_HASH"], "PostgreSQL image digest mismatch")
        snapshot.seek(0)
        with tarfile.open(fileobj=snapshot, mode="r:") as image:
            layer = tools["read_oci"](image)[tools["NIX_LAYER"] - 1]
            require(layer["digest"] == STORE_LAYER and layer["mediaType"] == "application/vnd.oci.image.layer.v1.tar+gzip",
                    "OCI notice layer identity mismatch")
            name = tools["blob_name"](layer["digest"])
            require(image.getmember(name).size == layer["size"], "OCI notice layer size mismatch")
            with tools["open_regular"](image, name) as packed:
                require("sha256:" + tools["read_digest"](packed) == STORE_LAYER, "OCI notice layer digest mismatch")
                packed.seek(0)
                with tarfile.open(fileobj=packed, mode="r|gz") as store:
                    return collect_layer(store, selected, tools["path_parts"])


def notice_archive(contents):
    encoded = BytesIO()
    with gzip.GzipFile(fileobj=encoded, mode="wb", filename="", mtime=0, compresslevel=9) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as bundle:
            for name, data in sorted(contents.items()):
                member = tarfile.TarInfo(name)
                member.size = len(data)
                member.mode = 0o644
                bundle.addfile(member, BytesIO(data))
    return encoded.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--notices", type=Path, required=True, help="New archive path for the retained notices")
    args = parser.parse_args()
    evidence = Path(__file__).resolve().parents[1]
    nar_dir = evidence / "P0-05-postgres-nar-content"
    try:
        nar_tool = nar_dir / "verify.py"
        reviewed_source = nar_tool.read_bytes()
        require(sha256(reviewed_source).hexdigest() == NAR_TOOL_SHA, "Changed reviewed NAR verifier")
        tools = {"__name__": "p0_reviewed_nar", "__file__": str(nar_tool)}
        exec(compile(reviewed_source, str(nar_tool), "exec"), tools)
        candidates = tools["locked_json"](evidence / "P0-05-postgres-nix-closure" / "notice-candidates.json", CANDIDATES_SHA)
        scanner = tools["locked_json"](evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", SCANNER_SHA)
        nar_data = gzip.decompress((nar_dir / "verification.json.gz").read_bytes())
        require(sha256(nar_data).hexdigest() == NAR_REPORT_SHA, "Changed reviewed NAR report")
        selected = select_notices(candidates, scanner, json.loads(nar_data), tools)
        archive = notice_archive(read_image(args.archive, selected, tools))
        with tempfile.NamedTemporaryFile(dir=args.notices.parent) as pending:
            pending.write(archive)
            pending.flush()
            os.link(pending.name, args.notices)
        report = {"archive_sha256": tools["ARCHIVE_HASH"], "manifest": tools["MANIFEST"], "config": tools["CONFIG"],
                  "source_layer": STORE_LAYER, "inputs": {"candidates": CANDIDATES_SHA, "scanner": SCANNER_SHA,
                                                           "nar_report": NAR_REPORT_SHA, "nar_tool": NAR_TOOL_SHA},
                  "notice_archive_sha256": sha256(archive).hexdigest(), "notice_archive_bytes": len(archive),
                  "notice_files": 13, "covered_store_outputs": 7, "other_nix_scanner_rows": 267,
                  "files": selected}
        print(json.dumps(report, indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
