import ast
from base64 import b64decode
from collections import defaultdict
import gzip
from hashlib import sha256
from io import BytesIO
import json
import lzma
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

BASE32 = "0123456789abcdfghijklmnpqrsvwxyz"
STORE = "/nix/store/"
CACHE_KEY_NAME = "cache.nixos.org-1"
CACHE_KEY = "6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY="
SONAMES = {"PAM": "libpam.so.0", "LZ4": "liblz4.so.1"}
TRUSTED_OWNERS = {"PAM": "0a7770b9f1e3267d", "LZ4": "8ae522a13a2d824f"}


def base32_decode(value):
    body = value.removeprefix("sha256:")
    result = sum(BASE32.index(ch) << (5 * index) for index, ch in enumerate(reversed(body)))
    return result.to_bytes(32, "little")


def base32_encode(b):
    integer = int.from_bytes(b, "little")
    return "".join(BASE32[integer >> shift & 31] for shift in reversed(range(0, 8 * len(b), 5)))


def unpack_objects(raw):
    public_key = Ed25519PublicKey.from_public_bytes(b64decode(CACHE_KEY, validate=True))
    objects = {}
    for descriptor in sorted(raw.glob("*.narinfo.gz")):
        pairs = [line.split(": ", 1) for line in gzip.decompress(
            descriptor.read_bytes(),
        ).decode("ascii").splitlines()]
        info = dict(pairs)
        assert len(info) == len(pairs), descriptor
        path = info["StorePath"]
        assert path.startswith(STORE)
        label = path.split("/")[-1].split("-")[0]
        assert descriptor.name == label + ".narinfo.gz"
        refs = [STORE + name for name in info["References"].split()]
        signature_key, signature_bytes = info["Sig"].split(":")
        assert signature_key == CACHE_KEY_NAME and refs == sorted(set(refs))
        fingerprint = ";".join(("1", path, info["NarHash"], info["NarSize"], ",".join(refs)))
        public_key.verify(b64decode(signature_bytes, validate=True), fingerprint.encode("ascii"))
        assert info["Compression"] == "xz"
        packed = (raw / (label + ".nar.xz")).read_bytes()
        assert len(packed) == int(info["FileSize"]) and sha256(packed).digest() == base32_decode(info["FileHash"])
        assert info["URL"] == "nar/" + info["FileHash"].split(":")[1] + ".nar.xz"
        unpacked = lzma.decompress(packed, format=lzma.FORMAT_XZ)
        assert len(unpacked) == int(info["NarSize"]) and sha256(unpacked).digest() == base32_decode(info["NarHash"])
        objects[path] = (unpacked, info, refs)
    assert len(objects) == 10 and len(list(raw.glob("*.nar.xz"))) == 10
    return objects


def padded_field(field):
    return struct.pack("<Q", len(field)) + field + b"\0" * (-len(field) % 8)


def get_field(stream):
    size, = struct.unpack("<Q", stream.read(8))
    blob = stream.read(size)
    assert len(blob) == size and stream.read(-size % 8) == b"\0" * (-size % 8)
    return blob


def regular_or_tree(blob):
    stream = BytesIO(blob)
    parsed = {}

    def require(*fields):
        assert tuple(get_field(stream) for _ in fields) == fields

    def node(path):
        require(b"(", b"type")
        node_type = get_field(stream)
        if node_type == b"directory":
            parsed[path] = ("directory", None)
            last = b""
            while True:
                token = get_field(stream)
                if token == b")":
                    break
                assert token == b"entry"
                require(b"(", b"name")
                name = get_field(stream)
                assert name > last and b"/" not in name
                require(b"node")
                node(path + (name.decode("utf8", "surrogateescape"),))
                require(b")")
                last = name
        elif node_type == b"regular":
            field = get_field(stream)
            executable = field == b"executable"
            if executable:
                require(b"")
                field = get_field(stream)
            assert field == b"contents"
            parsed[path] = ("executable" if executable else "file", get_field(stream))
            require(b")")
        else:
            assert node_type == b"symlink"
            require(b"target")
            parsed[path] = ("symlink", get_field(stream))
            require(b")")

    require(b"nix-archive-1")
    node(())
    assert not stream.read(1)
    return parsed


def signed_recipe(objects, path):
    data, info, refs = objects[path]
    data = regular_or_tree(data)[()][1]
    digest = sha256(data).digest()
    assert info["CA"] == "text:sha256:" + base32_encode(digest)
    name = path.rsplit("/", 1)[1].split("-", 1)[1]
    preimage = ":".join(("text", *refs, "sha256", digest.hex(), STORE.rstrip("/"), name))
    text_id = sha256(preimage.encode()).digest()
    folded = bytes(text_id[i] ^ (text_id[i + 20] if i < 12 else 0) for i in range(20))
    assert path == STORE + base32_encode(folded) + "-" + name
    call = ast.parse(data, mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "Derive"
    outputs, dependencies, _, platform, _, _, env = [ast.literal_eval(arg) for arg in call.args]
    attributes = dict(env)
    if "__json" in attributes:
        attributes = json.loads(attributes["__json"])
    return (dict((name, (path, hash_mode, hash_value)) for name, path, hash_mode, hash_value in outputs),
            dict(dependencies), platform, attributes, digest.hex())


def serialize_tar(archive, upstream_repo, upstream_revision):
    entries = {}
    roots = set()
    with tarfile.open(archive, "r:gz") as tar:
        for entry in tar:
            path = tuple(entry.name.rstrip("/").split("/"))
            assert all(part and part not in (".", "..") for part in path)
            roots.add(path[0])
            rel = path[1:]
            assert rel not in entries
            if entry.isfile():
                with tar.extractfile(entry) as data:
                    content = data.read()
                assert len(content) == entry.size
                entries[rel] = ("executable" if entry.mode & 0o100 else "file", content)
            elif entry.issym():
                entries[rel] = ("symlink", entry.linkname.encode("utf8", "surrogateescape"))
            else:
                assert entry.isdir()
                entries[rel] = ("directory", None)
    repo_name = upstream_repo.split("/")[-1]
    assert roots == {repo_name + "-" + upstream_revision}

    children = defaultdict(list)
    for rel in entries:
        if rel:
            assert entries[rel[:-1]][0] == "directory"
            children[rel[:-1]].append(rel)
    assert entries[()][0] == "directory"

    def serialize(rel):
        tag, value = entries[rel]
        yield from (b"(", b"type")
        if tag == "directory":
            yield b"directory"
            for child in sorted(children[rel], key=lambda c: c[-1].encode("utf8", "surrogateescape")):
                yield from (b"entry", b"(", b"name", child[-1].encode("utf8", "surrogateescape"), b"node")
                yield from serialize(child)
                yield b")"
        elif tag == "symlink":
            yield from (b"symlink", b"target", value)
        else:
            yield b"regular"
            if tag == "executable":
                yield from (b"executable", b"")
            yield from (b"contents", value)
        yield b")"

    expected = padded_field(b"nix-archive-1") + b"".join(map(padded_field, serialize(())))
    return expected, entries


def objdump_soname(binary, soname):
    with TemporaryDirectory() as temporary:
        binary_path = Path(temporary) / soname
        binary_path.write_bytes(binary)
        assert binary[:6] == b"\x7fELF\x02\x01"
        assert struct.unpack_from("<H", binary, 18)[0] == 183
        command = subprocess.run(
            ["xcrun", "llvm-objdump", "-p", str(binary_path)],
            capture_output=True, text=True, check=True,
            env={"DEVELOPER_DIR": "/Applications/Xcode.app/Contents/Developer"},
        )
        assert re.findall(r"^\s+SONAME\s+(\S+)$", command.stdout, re.M) == [soname]


def run(evidence):
    raw = evidence / "P0-05-postgres-pam-lz4-notices" / "raw"
    owner_index = json.loads((evidence / "P0-05-postgres-refreshed-owner-index/verification.json").read_bytes())
    elf_prior = json.loads((evidence / "P0-05-postgres-server-dependencies/dependencies.json").read_bytes())
    results = json.loads((raw.parent / "verification.json").read_bytes())
    objects = unpack_objects(raw)
    assert results["image"] == elf_prior["image"]
    assert len(results["prior_receipts"]) == 2
    for relative, digest in results["prior_receipts"].items():
        assert sha256((evidence / relative).read_bytes()).hexdigest() == digest
    assert results["exact_registered_build_attribution_verified"] is False
    receipts = {}
    for family, requested in SONAMES.items():
        record = results["owners"][family]
        owner_id = TRUSTED_OWNERS[family]
        owner = owner_index["owners"][owner_id]
        assert requested == record["library"] and owner_id == owner["id"] == record["owner"]
        assert owner["store_path"] == record["store_output"]
        assert owner["registered_recipe_available"] is False
        chosen, = [item for item in elf_prior["elf"]["runpath"] if item["scanner_owner"]["id"] == owner_id]
        assert requested in elf_prior["elf"]["needed"] and chosen["store_path"] == owner["store_path"]
        assert chosen["directory"] == owner["store_path"] + "/lib"
        assert chosen["scanner_owner"] == dict(id=owner_id, name=owner["name"], version=owner["version"])
        output_nar, output_info, _ = objects[record["store_output"]]
        assert "sha256:" + sha256(output_nar).hexdigest() == owner["registered_nar_hash"] == record["registered_nar_hash"]
        assert STORE + output_info["Deriver"] == owner["deriver"] == record["registered_deriver"]
        package = regular_or_tree(output_nar)
        filename = ("lib", requested)
        entry = package[filename]
        if entry[0] == "symlink":
            entry = package[("lib", entry[1].decode())]
        objdump_soname(entry[1], requested)
        candidate, = owner["observed_outputs"]
        recipe = record["candidate_recipe"]
        assert candidate["deriver"] == recipe != owner["deriver"]
        outputs, dependencies, platform, environment, digest = signed_recipe(objects, recipe)
        assert platform == candidate["platform"] == "aarch64-linux"
        assert outputs[candidate["output"]] == (owner["store_path"], "", "")
        assert record["candidate_recipe_sha256"] == digest == candidate["deriver_sha256"]
        inputs = {row["source"] for row in record["candidate_inputs"]}
        raw_patches = environment.get("patches") or []
        patches = raw_patches.split() if isinstance(raw_patches, str) else raw_patches
        assert inputs == {environment["src"], *patches}
        receipt = {"candidate": recipe, "registered": owner["deriver"],
                   "expected_soname": requested, "source": None, "patches": []}
        for source in record["candidate_inputs"]:
            dependency_recipe = source["recipe"]
            assert dependencies[dependency_recipe] == ["out"]
            input_outputs, _, _, input_attributes, input_recipe_digest = signed_recipe(objects, dependency_recipe)
            source_path, kind, fixed = input_outputs["out"]
            expected_hash = source["source_sha256"]
            assert source_path == source["source"] and fixed == expected_hash
            assert source["recipe_sha256"] == input_recipe_digest
            assert source["declared_urls"] == input_attributes.get("urls", input_attributes.get("url"))
            cached_nar, cached_info, _ = objects[source_path]
            if kind == "r:sha256":
                assert cached_info["CA"] == "fixed:r:sha256:" + base32_encode(bytes.fromhex(fixed))
                url = source["archive_acquisition_url"]
                coordinate = re.fullmatch(r"https://codeload.github.com/([a-zA-Z0-9-]+/[a-zA-Z0-9-]+)/tar.gz/([a-f0-9]{40})", url)
                assert coordinate
                repo, rev = coordinate.groups()
                assert source["archive_root"] == repo.split("/")[-1] + "-" + rev
                archive = raw / (rev + ".tar.gz")
                assert source["archive_sha256"] == sha256(archive.read_bytes()).hexdigest()
                recreated, tree = serialize_tar(archive, repo, rev)
                assert sha256(recreated).hexdigest() == expected_hash
                assert recreated == cached_nar
                notice_count = 0
                for name, notice_hash in source["notices"].items():
                    notice_tag, file_contents = tree[tuple(name.split("/"))]
                    assert notice_tag in ("file", "executable")
                    stored = raw / "notices" / family / (name + ".gz")
                    assert file_contents == gzip.decompress(stored.read_bytes())
                    assert sha256(file_contents).hexdigest() == notice_hash
                    notice_count += 1
                assert notice_count == {"PAM": 3, "LZ4": 7}[family]
                if family == "PAM":
                    assert tree[("libpamc", "License")][1] != tree[("COPYING",)][1]
                receipt["source"] = {"members": len(tree), "archive_sha256": source["archive_sha256"],
                                     "normalized_bytes": len(recreated), "normalized_sha256": expected_hash,
                                     "notice_count": notice_count}
            else:
                assert kind == "sha256" and source_path in patches
                assert cached_info["CA"] == "fixed:sha256:" + base32_encode(bytes.fromhex(fixed))
                patch = regular_or_tree(cached_nar)[()][1]
                assert sha256(patch).hexdigest() == fixed
                receipt["patches"].append({"source": source_path, "bytes": len(patch), "sha256": fixed})
        receipts[family] = receipt
    expected_misses = {
        ("https://" + host + "/" + receipt["registered"].split("/")[-1].split("-")[0] + ".narinfo", "404")
        for host in ("cache.nixos.org", "supabase.cachix.org") for receipt in receipts.values()
    }
    observed = {tuple(line.split()) for line in (raw.parent / "registered-cache-misses.txt").read_text().splitlines()}
    assert observed == expected_misses
    print(json.dumps({"object_signatures": len(objects), "recorded_cache_misses": len(observed),
                      "owners": receipts}, indent=2))


run(Path(sys.argv[1]) / "evidence")
