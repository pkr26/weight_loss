"""Bind the locked PostgreSQL gosu binary to three observed Go module sources."""

import argparse
from base64 import b64encode
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import stat
import struct
import subprocess
import tarfile
import tempfile
import zipfile


NAR_TOOL = "ac1da667e6b06ede063b16c1b406ee037aa93f7b8f9f3ad620fe95801978a4a2"
SCANNER = "8ef627dba2cb57a04b3a7a6aeee568f4d46249e4dc5026bde41df3c39e5614fa"
DOWNLOAD_RECEIPT = "95b060b77037cb887c339b99c81a33febcb1f331f57121e828d78b79c4a91dac"
GO_BINARY = "e22f7267b6aa79b1d460e509eff04806401b84e11c2cd772d967c93fc7bb556f"
GO_VERSION = "go1.26.1"
GOSU_BINARY = "17a3f6771d1f2b79d355d36610087bac353cb8da4ba3328782836e3a450739e9"
GOSU_PATH = ("usr", "local", "bin", "gosu")
LAYER = "sha256:c516406ea4b16b11c38ade72c073a13d6d1ce7c245a0e41b1165a2b385130d9d"
DIFF_ID = "sha256:4af0562b86fe5ff759e1394543a77d6c3a43dc11fa19448894bff5a51534d9d2"
LAYER_NUMBER = 6

MODULES = {
    "github.com/tianon/gosu": {
        "version": "v0.0.0-20250923190938-6456aaa0f3c8", "scanner_id": "026e95cd6a2de04b",
        "vcs_revision": "6456aaa0f3c854d199d0f037f068eb97515b7513", "vcs_time": "2025-09-23T19:09:38Z",
        "zip_sha256": "b7d2124c326cc8f2c891044b708483ce2f10c360b0b254a0ddfce345f97b6e19",
        "h1": "h1:HIpXk5mGBQGfOqcaBbRT4Vnss8NPICnMGlD5xTlPBdQ=",
        "mod_h1": "h1:SwhRwWsO6iqXZN9CpIaU9CnOrUqpWDINW16KaaSqnrU=",
        "notices": {"LICENSE": "gosu-LICENSE.txt"},
    },
    "github.com/moby/sys/user": {
        "version": "v0.1.0", "scanner_id": "d1e0d8a1f6afff10",
        "vcs_revision": "c0711cde08c8fa33857a2c28721659267f49b5e2",
        "zip_sha256": "85178932dc13b1c404c32e1b9f68fe88bf0b43e57dda39f24c45113e0bcf00ee",
        "h1": "h1:WmZ93f5Ux6het5iituh9x2zAG7NFY9Aqi49jjE1PaQg=",
        "mod_h1": "h1:fKJhFOnsCN6xZ5gSfbM6zaHGgDJMrqt9/reuj4T7MmU=",
        "notices": {"LICENSE": "moby-sys-user-LICENSE.txt"},
    },
    "golang.org/x/sys": {
        "version": "v0.1.0", "scanner_id": "a9022c71990dad52",
        "vcs_revision": "95e765b1cc43ac521bd4fd501e00774e34401449",
        "zip_sha256": "e7cbe58ed3745ba63d482fe82603119bd635f9a5dd914ed95a4c1826fdcf54a7",
        "h1": "h1:kunALQeHf1/185U1i0GOB/fy1IPRDDpuoOOqRReG57U=",
        "mod_h1": "h1:oPkhp1MJrh7nUepCBck5+mAzfO9JrbApNNgaTdGDITg=",
        "notices": {"LICENSE": "x-sys-LICENSE.txt", "PATENTS": "x-sys-PATENTS.txt"},
    },
}
GOSU = "github.com/tianon/gosu"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def scan_gosu(layer, path_parts):
    result = None
    for member in layer:
        path = path_parts(member.name)
        if not path:
            require(member.isdir(), "Tar root must be a directory")
            continue
        require(len(path) <= len(GOSU_PATH) or path[:len(GOSU_PATH)] != GOSU_PATH,
                "Unexpected descendants of the gosu executable")
        parent, name = path[:-1], path[-1]
        if name.startswith(".wh."):
            hidden = parent + (name[4:],)
            opaque = name == ".wh..wh..opq" and parent == GOSU_PATH[:len(parent)]
            require(not (opaque or hidden == GOSU_PATH[:len(hidden)]), "Gosu or its parent is hidden by a whiteout")
        elif path == GOSU_PATH:
            require(result is None and member.isfile() and member.sparse is None and member.size == 1769634
                    and stat.S_IMODE(member.mode) == 0o755,
                    "Gosu path is duplicate or is not the expected regular file")
            with layer.extractfile(member) as source:
                result = source.read()
            require(sha256(result).hexdigest() == GOSU_BINARY, "Gosu file digest mismatch")
        elif path == GOSU_PATH[:len(path)]:
            require(member.isdir(), "Gosu parent path is not a directory")
    return result


def extract_gosu(archive_path, tools):
    with tempfile.TemporaryFile() as snapshot:
        with archive_path.open("rb") as archive:
            require(tools["read_digest"](archive, snapshot) == tools["ARCHIVE_HASH"], "PostgreSQL archive digest mismatch")
        snapshot.seek(0)
        with tarfile.open(fileobj=snapshot, mode="r:") as image:
            layers = tools["read_oci"](image)
            with tools["open_regular"](image, tools["blob_name"](tools["CONFIG"])) as config:
                diff_ids = json.load(config)["rootfs"]["diff_ids"]
            require(len(diff_ids) == len(layers) and diff_ids[LAYER_NUMBER - 1] == DIFF_ID,
                    "Gosu OCI uncompressed layer index differs")
            gosu = None
            for number, layer in enumerate(layers, 1):
                name = tools["blob_name"](layer["digest"])
                require(layer["mediaType"] == "application/vnd.oci.image.layer.v1.tar+gzip"
                        and image.getmember(name).size == layer["size"], "Unexpected OCI layer encoding or size")
                with tools["open_regular"](image, name) as blob:
                    if number == LAYER_NUMBER:
                        data = blob.read()
                        require(layer["digest"] == "sha256:" + sha256(data).hexdigest() == LAYER,
                                "Gosu compressed layer digest mismatch")
                        raw = gzip.decompress(data)
                        require("sha256:" + sha256(raw).hexdigest() == DIFF_ID, "Gosu DiffID mismatch")
                        with tarfile.open(fileobj=BytesIO(raw), mode="r:") as tree:
                            gosu = scan_gosu(tree, tools["path_parts"])
                    else:
                        with tarfile.open(fileobj=blob, mode="r|gz") as tree:
                            require(scan_gosu(tree, tools["path_parts"]) is None, "Unexpected additional gosu file")
            require(gosu and gosu[:7] == b"\x7fELF\x02\x01\x01"
                    and struct.unpack_from("<HH", gosu, 16) == (2, 183), "Missing Linux ARM64 gosu ELF")
            return gosu


def read_buildinfo(go, gosu):
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        tool = work / "go"
        go_data = go.read_bytes()
        require(sha256(go_data).hexdigest() == GO_BINARY, "Unexpected Go reader digest")
        tool.write_bytes(go_data)
        tool.chmod(0o700)
        data = work / "gosu"
        data.write_bytes(gosu)
        env = {"GOENV": "off", "GOTOOLCHAIN": "local", "GOWORK": "off", "GOPROXY": "off",
               "GOSUMDB": "off", "GOROOT": str(go.resolve().parent.parent)}
        run = subprocess.run([str(tool), "version", "-m", "-json", str(data)], cwd=work,
                             env=env, capture_output=True, timeout=30, check=True)
        return json.loads(run.stdout)


def build_bindings(build):
    require(build["GoVersion"] == GO_VERSION and build["Path"] == build["Main"]["Path"] == GOSU,
            "Unexpected Go build tool or main path")
    settings = {row["Key"]: row["Value"] for row in build["Settings"]}
    require(len(settings) == len(build["Settings"]) and all(settings.get(key) == value for key, value in {
        "GOOS": "linux", "GOARCH": "arm64", "CGO_ENABLED": "0", "-compiler": "gc", "-ldflags": "-s -w",
        "vcs": "git", "vcs.modified": "false",
        "vcs.revision": MODULES[GOSU]["vcs_revision"], "vcs.time": MODULES[GOSU]["vcs_time"],
    }.items()), "Go build settings differ from pinned platform or VCS metadata")
    entries = [build["Main"], *build["Deps"]]
    known = {row["Path"]: row for row in entries}
    require(len(entries) == len(known) == len(MODULES) and known.keys() == MODULES.keys(), "Go module inventory mismatch")
    for name, module in MODULES.items():
        row = known[name]
        require("Replace" not in row and row["Version"] == module["version"]
                and row.get("Sum") == (None if name == GOSU else module["h1"]), "Embedded Go version or module sum mismatch")
    return known


def hash1(members):
    listed = sha256()
    for name, data in sorted(members.items()):
        require("\n" not in name, "Invalid Go module member filename")
        listed.update(f"{sha256(data).hexdigest()}  {name}\n".encode("utf-8"))
    return "h1:" + b64encode(listed.digest()).decode("ascii")


def verify_module(cache, evidence, name, spec, origin, path_parts):
    version = spec["version"]
    prefix = f"{name}@{version}/"
    module_dir = cache / name / "@v"
    raw = (module_dir / f"{version}.zip").read_bytes()
    require(sha256(raw).hexdigest() == spec["zip_sha256"], f"Changed Go proxy bytes for {name}")
    with zipfile.ZipFile(BytesIO(raw)) as archive:
        members = {}
        for entry in archive.infolist():
            path = entry.filename
            mode = stat.S_IFMT(entry.external_attr >> 16)
            require(entry.orig_filename == path and path.startswith(prefix) and "/".join(path_parts(path)) == path
                    and path not in members and mode in (0, stat.S_IFREG),
                    "Invalid or duplicate Go proxy member")
            members[path] = archive.read(entry)
    require(hash1(members) == spec["h1"], f"Go proxy module sum mismatch for {name}")
    mod = (module_dir / f"{version}.mod").read_bytes()
    require(hash1({"go.mod": mod}) == spec["mod_h1"] and members[prefix + "go.mod"] == mod,
            f"Go module manifest checksum mismatch for {name}")
    info = json.loads((module_dir / f"{version}.info").read_bytes())
    require(info["Version"] == version and info["Origin"] == origin
            and (name != GOSU or info["Time"] == spec["vcs_time"]), f"Go proxy revision metadata differs for {name}")
    notices = {}
    for source, label in spec["notices"].items():
        data = members[prefix + source]
        require((evidence / "notices" / label).read_bytes() == data, f"Retained notice differs for {name}/{source}")
        notices[source] = {"file": "notices/" + label, "sha256": sha256(data).hexdigest(), "size": len(data)}
    go_sum = members.get(prefix + "go.sum", b"").decode("utf-8").splitlines() if name == GOSU else []
    return {"zip_sha256": spec["zip_sha256"], "h1": spec["h1"], "mod_h1": spec["mod_h1"],
            "source_origin": origin, "source_file_count": len(members), "notices": notices}, go_sum


def source_records(receipt):
    expected = {"go_version": GO_VERSION + " darwin/arm64", "GOPROXY": "https://proxy.golang.org",
                "GOSUMDB": "sum.golang.org", "GONOSUMDB": "none", "GOPRIVATE": "",
                "initial_cache": "owned_empty", "exit": 0}
    require(all(receipt[key] == value for key, value in expected.items()), "Unqualified Go download receipt")
    rows = {row["Path"]: row for row in receipt["modules"]}
    require(len(rows) == len(receipt["modules"]) == len(MODULES) and rows.keys() == MODULES.keys(),
            "Go download receipt inventory mismatch")
    for name, spec in MODULES.items():
        row = rows[name]
        require(row["Version"] == spec["version"] and row["Sum"] == spec["h1"] and row["GoModSum"] == spec["mod_h1"]
                and row["Origin"]["VCS"] == "git" and row["Origin"]["Hash"] == spec["vcs_revision"],
                "Go source observation differs from pinned checksums or revision")
    return rows


def verify(archive, go, cache, evidence):
    tool = evidence.parent / "P0-05-postgres-nar-content" / "verify.py"
    source = tool.read_bytes()
    require(sha256(source).hexdigest() == NAR_TOOL, "Changed reviewed OCI helper")
    tools = {"__name__": "p0_reviewed_nar", "__file__": str(tool)}
    exec(compile(source, str(tool), "exec"), tools)
    sources = source_records(tools["locked_json"](evidence / "module-download-receipt.json", DOWNLOAD_RECEIPT))
    scanner_file = evidence.parent / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json"
    scanner_rows = tools["locked_json"](scanner_file, SCANNER)
    scanner = {row["id"]: row for row in scanner_rows}
    require(len(scanner) == len(scanner_rows) == 326, "PostgreSQL scanner row inventory mismatch")
    gosu = extract_gosu(archive, tools)
    build = read_buildinfo(go, gosu)
    embedded = build_bindings(build)
    modules = {}
    for name, spec in MODULES.items():
        row = scanner[spec["scanner_id"]]
        require(row["name"] == name and row["version"] == spec["version"] and row["type"] == "go-module"
                and row["purl"] == f'pkg:golang/{name}@{spec["version"]}', "Scanner module identity mismatch")
        observed, go_sum = verify_module(cache, evidence, name, spec, sources[name]["Origin"], tools["path_parts"])
        if name == GOSU:
            for dependency, details in MODULES.items():
                if dependency != GOSU:
                    require(f'{dependency} {details["version"]} {details["h1"]}' in go_sum
                            and f'{dependency} {details["version"]}/go.mod {details["mod_h1"]}' in go_sum,
                            "Gosu source go.sum differs from the embedded dependency evidence")
        modules[name] = {"version": row["version"], "scanner_id": row["id"], "scanner_licenses": row["licenses"],
                         "embedded_h1": embedded[name].get("Sum"), **observed}
    return {"archive_sha256": tools["ARCHIVE_HASH"], "manifest": tools["MANIFEST"], "config": tools["CONFIG"],
            "layer_number": LAYER_NUMBER, "layer": LAYER, "diff_id": DIFF_ID, "gosu_path": "/" + "/".join(GOSU_PATH),
            "gosu_sha256": GOSU_BINARY, "go_reader_sha256": GO_BINARY, "download_receipt_sha256": DOWNLOAD_RECEIPT,
            "buildinfo": build, "modules": modules}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--go", required=True, type=Path)
    parser.add_argument("--module-download-cache", required=True, type=Path)
    args = parser.parse_args()
    try:
        evidence = Path(__file__).resolve().parent
        result = verify(args.archive, args.go, args.module_download_cache, evidence)
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, KeyError, ValueError, tarfile.TarError, zipfile.BadZipFile, subprocess.SubprocessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
