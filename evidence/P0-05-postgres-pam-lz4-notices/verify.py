"""Verify the candidate notice chains for two locked PostgreSQL search roots."""

import ast
import base64
import gzip
from hashlib import sha256
from io import BytesIO
import json
import lzma
from pathlib import Path
import re
import runpy
import tarfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

if not __debug__:
    raise RuntimeError("Run notice verification without Python optimization.")

SCOPE = Path(__file__).resolve().parent
EVIDENCE = SCOPE.parent
RAW = SCOPE / "raw"
STORE = "/nix/store/"
SERVER_RECEIPT = "P0-05-postgres-server-dependencies/dependencies.json"
SERVER_RECEIPT_SHA256 = "5434d79aeccb194e283eadd106326e9672c141e563bb8dc5c6bbfaf8c6f20296"
OWNER_RECEIPT = "P0-05-postgres-refreshed-owner-index/verification.json"
CACHE = runpy.run_path(str(EVIDENCE / "P0-05-postgres-cached-recipes/verify.py"))
RECURSIVE = runpy.run_path(str(EVIDENCE / "P0-05-postgres-recursive-source-notices/verify.py"))
NAR_TOOLS = runpy.run_path(str(EVIDENCE / "P0-05-postgres-nar-content/verify.py"))
ATTRIBUTES = runpy.run_path(str(EVIDENCE / "P0-05-postgres-nix-source-coordinates/verify.py"))["attributes"]
PUBLIC_KEY = Ed25519PublicKey.from_public_bytes(base64.b64decode(CACHE["CACHE_PUBLIC_KEY"]))

OWNERS = {
    "PAM": ("0a7770b9f1e3267d", "libpam.so.0"),
    "LZ4": ("8ae522a13a2d824f", "liblz4.so.1"),
}
SOURCE_ARCHIVES = {
    "PAM": (
        "linux-pam/linux-pam", "693c4f75b10b25e09f70fe0b22f41bdcf9a48968",
        "ef4ff7be2b158a06b2961eea610c81bb6fff6b0a9c0826f880bd1a632e876b55",
    ),
    "LZ4": (
        "lz4/lz4", "ebb370ca83af193212df4dcbadcc5d87bc0de2f0",
        "eb1a93e934d4fd29df6e2061ba0bf447568561764d758f4a5662c0e29370ffa9",
    ),
}


def load_nar(store_path):
    token = Path(store_path).name.split("-", 1)[0]
    with gzip.open(RAW / f"{token}.narinfo.gz", "rb") as archive:
        descriptor = archive.read(16_001)
    assert len(descriptor) <= 16_000
    fields = [line.split(": ", 1) for line in descriptor.decode("ascii").splitlines()]
    info = dict(fields)
    references = [STORE + ref for ref in info["References"].split()]
    assert len(fields) == len(info) and info["StorePath"] == store_path
    assert references == sorted(set(references)) and info["Compression"] == "xz"
    file_hash = CACHE["hash_from_nix32"](info["FileHash"])
    assert info["URL"] == f"nar/{info['FileHash'][7:]}.nar.xz"
    key, encoded = info["Sig"].split(":", 1)
    assert key == CACHE["CACHE_KEY_ID"]
    signed = ";".join(["1", store_path, info["NarHash"], info["NarSize"], ",".join(references)])
    PUBLIC_KEY.verify(base64.b64decode(encoded, validate=True), signed.encode("ascii"))

    compressed_path = RAW / f"{token}.nar.xz"
    assert compressed_path.stat().st_size == int(info["FileSize"]) <= 10_000_000
    compressed = compressed_path.read_bytes()
    assert sha256(compressed).digest() == file_hash
    size = int(info["NarSize"])
    assert 0 < size < 25_000_000
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=32 * 1024 * 1024)
    content = decoder.decompress(compressed, max_length=size + 1)
    assert len(content) == size and decoder.eof and not decoder.unused_data
    assert sha256(content).digest() == CACHE["hash_from_nix32"](info["NarHash"])
    return info, content, references


def flat_content(nar):
    reader = RECURSIVE["NarReader"](nar)
    for token in (b"nix-archive-1", b"(", b"type", b"regular", b"contents"):
        reader.expect(token)
    content = reader.field()
    reader.expect(b")")
    assert reader.stream.tell() == len(nar)
    return content


def load_recipe(store_path):
    info, nar, references = load_nar(store_path)
    content = flat_content(nar)
    digest = sha256(content).digest()
    assert info["CA"] == "text:sha256:" + CACHE["nix32"](digest)
    assert CACHE["text_store_path"](Path(store_path).name[33:], digest, references) == store_path
    call = ast.parse(content.decode("ascii"), mode="eval").body
    assert isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
    assert call.func.id == "Derive" and not call.keywords
    outputs, dependencies, _, platform, _, _, environment = map(ast.literal_eval, call.args)
    return outputs, dependencies, platform, ATTRIBUTES(dict(environment)), digest.hex()


def notices(label, nar):
    names = re.compile(r"(license|licence|notice|copying|copyright)([._-].*)?", re.I)
    files = RECURSIVE["NarReader"](nar).read()
    selected = {}
    for parts, notice in files.items():
        if len(parts) <= 3 and names.fullmatch(parts[-1]):
            path = Path(*parts)
            with gzip.open(RAW / "notices" / label / (str(path) + ".gz"), "rb") as archive:
                assert archive.read(len(notice) + 1) == notice
            selected[str(path)] = sha256(notice).hexdigest()
    expected = {"COPYING", "Copyright", "libpamc/License"} if label == "PAM" else {"LICENSE", "lib/LICENSE", "programs/COPYING"}
    assert expected <= set(selected)
    return selected


def verify_inputs(label, source, patches, dependencies):
    pending = {source, *patches}
    records = []
    for recipe, labels in dependencies:
        if recipe.endswith(("-source.drv", ".patch.drv")):
            outputs, _, _, environment, recipe_digest = load_recipe(recipe)
            (output, store_path, hash_type, digest), = [value for value in outputs if value[0] in labels]
            assert output == "out" and store_path in pending
            pending.remove(store_path)
            info, nar, _ = load_nar(store_path)
            ca_mode = "fixed:r:" if store_path == source else "fixed:"
            assert info["CA"] == ca_mode + "sha256:" + CACHE["nix32"](bytes.fromhex(digest))
            row = {"recipe": recipe, "source": store_path, "recipe_sha256": recipe_digest,
                   "source_sha256": digest, "declared_urls": environment.get("urls", environment.get("url"))}
            if store_path == source:
                assert hash_type == "r:sha256" and sha256(nar).hexdigest() == digest
                repo, revision, archive_digest = SOURCE_ARCHIVES[label]
                archive = RAW / f"{revision}.tar.gz"
                assert archive.stat().st_size <= 4_000_000
                compressed = archive.read_bytes()
                assert sha256(compressed).hexdigest() == archive_digest
                with tarfile.open(fileobj=BytesIO(compressed), mode="r:gz") as tree:
                    _, root, tree_receipt = RECURSIVE["source_tree"](tree, NAR_TOOLS)
                assert root == f"{repo.split('/')[-1]}-{revision}"
                assert tree_receipt == {"hash": "sha256:" + digest, "size": len(nar)}
                row.update(archive_acquisition_url=f"https://codeload.github.com/{repo}/tar.gz/{revision}",
                           archive_sha256=archive_digest, archive_root=root, notices=notices(label, nar))
            else:
                assert hash_type == "sha256" and sha256(flat_content(nar)).hexdigest() == digest
            records.append(row)
    assert not pending
    return records


def verify_owner(label, coordinates, owner_index, elf):
    owner_id, library = coordinates
    owner = owner_index[owner_id]
    store_path = owner["store_path"]
    runpath, = [entry for entry in elf["runpath"] if entry["scanner_owner"]["id"] == owner_id]
    assert owner["id"] == owner_id
    assert runpath["scanner_owner"] == {key: owner[key] for key in ("id", "name", "version")}
    assert runpath["store_path"] == store_path and runpath["directory"] == f"{store_path}/lib"
    assert library in elf["needed"]
    info, nar, _ = load_nar(store_path)
    assert "sha256:" + sha256(nar).hexdigest() == owner["registered_nar_hash"]
    assert STORE + info["Deriver"] == owner["deriver"]
    assert any(path[0] == "lib" and path[-1].startswith(library + ".")
               for path in RECURSIVE["NarReader"](nar).read())
    candidate, = owner["observed_outputs"]
    recipe = candidate["deriver"]
    outputs, dependencies, platform, environment, digest = load_recipe(recipe)
    assert digest == candidate["deriver_sha256"] and platform == "aarch64-linux"
    assert [row for row in outputs if row[0] == candidate["output"]] == [(candidate["output"], store_path, "", "")]
    patches = environment.get("patches") or []
    if isinstance(patches, str):
        patches = patches.split()
    return {"owner": owner_id, "library": library, "store_output": store_path,
            "registered_deriver": owner["deriver"], "registered_nar_hash": owner["registered_nar_hash"],
            "candidate_recipe": recipe, "candidate_recipe_sha256": digest,
            "candidate_inputs": verify_inputs(label, environment["src"], patches, dependencies)}


def read_receipt(path, digest):
    data = (EVIDENCE / path).read_bytes()
    assert sha256(data).hexdigest() == digest, f"Changed input receipt: {path}"
    return json.loads(data)


def main():
    server = read_receipt(SERVER_RECEIPT, SERVER_RECEIPT_SHA256)
    owner_digest = server["input_sha256"][f"evidence/{OWNER_RECEIPT}"]
    index = read_receipt(OWNER_RECEIPT, owner_digest)
    results = {label: verify_owner(label, coordinates, index["owners"], server["elf"])
               for label, coordinates in OWNERS.items()}
    print(json.dumps({"image": server["image"], "scope": "candidate source and notice associations",
                      "prior_receipts": {SERVER_RECEIPT: SERVER_RECEIPT_SHA256, OWNER_RECEIPT: owner_digest},
                      "exact_registered_build_attribution_verified": False, "owners": results}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
