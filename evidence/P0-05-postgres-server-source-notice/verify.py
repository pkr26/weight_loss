"""Tie the locked PostgreSQL server derivation to exact upstream notice files."""

import argparse
import ast
from base64 import b64encode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile
import tempfile


NAR_TOOL = "ac1da667e6b06ede063b16c1b406ee037aa93f7b8f9f3ad620fe95801978a4a2"
OWNERSHIP = "075f029e68b37a0adb5c19a398508391b5a951f8a6a4d2bd6e587b99cfec4b67"
LAYER = "sha256:4bc8eb6830337113c5c5105c32e55d9133b2956e53ba6972b6c8b469fefb5e5b"
PREFIX = "/nix/store/"
PACKAGE = PREFIX + "axzw4y8zm4i1q6kay5rgkqavn2p1lzll-postgresql-17.6"
PACKAGE_DRV = PREFIX + "q9i9a4b4y5a125lwfr6mnx8szy96rjj3-postgresql-17.6.drv"
SOURCE_DRV = PREFIX + "filvfakcxf0i7gwy9hrmm999ngjya43h-postgresql-17.6.tar.bz2.drv"
LOCALE_DRV = PREFIX + "0faxgidchb85r35asyjmr7zqdlk4jp6v-locale-binary-path.patch.drv"
SOURCE_NAME = "postgresql-17.6.tar.bz2"
SOURCE_OUT = PREFIX + "4zix3y6fj2192hhn8bs706s2gqlpr644-" + SOURCE_NAME
SOURCE_SHA = "e0630a3600aea27511715563259ec2111cd5f4353a4b040e0be827f94cd7a8b0"
CHECKSUM_SHA = "474a998f11a9c0f0ea98b7e4c116b0fb80f5032d4ee05e3d4827687ef18a6211"
LOCALE_TEMPLATE = PREFIX + "d8qd0qlvgq7fl5lay6vdz73v5bnjj3r5-locale-binary-path.patch"
LOCALE_OUT = PREFIX + "r601gpsx8cd1plvsc8lx2fpp9vigw2nx-locale-binary-path.patch"
LOCALE_BINARY = PREFIX + "js3xsm649ghc28r1hvrmrwjjghgrs8s5-glibc-2.40-66-bin/bin/locale"
DERIVATIONS = {
    PACKAGE_DRV: "b8090121c6cf52004da08d3b5c95e572bc608be78371b6161c428455b4c1e30a",
    SOURCE_DRV: "87bac19386846230c1d4809f6843e6a8b1905bc593aead05ad0a0fcc7661814e",
    LOCALE_DRV: "24f727edd7fb36c63848f970fc230ddf267101bfe2690dfa7b9c069de85ca96b",
}
PATCH_TARGETS = {
    PREFIX + "2hippmr9naclnhlk1w0ddz4prhk1ggih-relative-to-symlinks-16+.patch": (
        "src/common/exec.c", "7c52a99c0d045a293955b3f606126b0dc9b5e9067f7e478a14727e7f1477bde9"),
    PREFIX + "dzx9iq7nnh3r66kn76cwjq49kzgvvssf-less-is-more.patch": (
        "src/include/fe_utils/print.h", "a8a7ce142fa22202671dce7265e5fee619ad2141c4deac25fb0f341693cdfaea"),
    PREFIX + "ifwqjz1y50p92h4hpr3qcqg99ics3kn9-paths-for-split-outputs.patch": (
        "src/common/config_info.c", "9f129ea6baf0ab4e488ef9b9787d6ae79db54236f931cba36c95d64a6deaf1fa"),
    PREFIX + "0w31amnx11bkgf9kwvjppiskg5sad5yc-specify_pkglibdir_at_runtime.patch": (
        "src/port/path.c", "b1f4bbb7f79d46fffba96e7badc49814bb28ea2528e1a04397bee8353a94761f"),
    PREFIX + "zp3wdx74ahiqyx97djx285im92sg881q-paths-with-postgresql-suffix.patch": (
        "src/Makefile.global.in", "cddbd15c0a96169f8899b25c571a669206dc986e449822ca2d56b5f9a2260cb3"),
    LOCALE_OUT: ("src/backend/commands/collationcmds.c", "14f6e1341cef06a42cb228010698555b222cc3060e0006053ccbaa541d8dd6f7"),
    PREFIX + "5103krcj82l78xz6dkqw8scwf510wfz3-socketdir-in-run-13+.patch": (
        "src/include/pg_config_manual.h", "47c241c19e876b28da5eecbf4c73c7e92cbb3a9815961d74e8908d74af30a17e"),
}
NOTICES = {
    "COPYRIGHT": ("COPYRIGHT.txt", "5ed3ce5c9373dff7f98b1fae7a6c7ccd98df7d734d46d24c1bcebf1240be8307"),
    "doc/src/sgml/legal.sgml": ("legal.sgml", "e82c36102dc9226c18f5312cfc33775b641b30190e4989e31f59a7c0568143d2"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def spec_pairs(items):
    pairs = list(items)
    result = dict(pairs)
    require(len(result) == len(pairs), "Duplicate data item in derivation")
    return result


def string_list(values):
    return isinstance(values, list) and all(isinstance(value, str) for value in values)


def parse_derivation(content, expected_sha):
    require(sha256(content).hexdigest() == expected_sha, "Image derivation digest differs")
    call = ast.parse(content.decode("utf-8"), mode="eval").body
    require(isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "Derive"
            and len(call.args) == 7 and not call.keywords, "Unsupported derivation format")
    outputs, deps, source_paths, system, builder, args, env = (ast.literal_eval(argument) for argument in call.args)
    require(system == "aarch64-linux" and isinstance(builder, str) and builder.startswith(PREFIX)
            and string_list(args) and string_list(source_paths), "Unexpected derivation platform, builder or argument list")
    require(isinstance(outputs, list) and all(isinstance(row, tuple) and len(row) == 4 and string_list(list(row)) for row in outputs)
            and isinstance(deps, list) and all(isinstance(row, tuple) and len(row) == 2 and isinstance(row[0], str)
                                              and string_list(row[1]) for row in deps)
            and isinstance(env, list) and all(isinstance(row, tuple) and len(row) == 2 and string_list(list(row)) for row in env),
            "Unexpected derivation field types")
    result_outputs = spec_pairs((label, [path, algorithm, digest]) for label, path, algorithm, digest in outputs)
    return result_outputs, spec_pairs(deps), source_paths, spec_pairs(env)


def image_members(path, tools):
    expected = set(DERIVATIONS) | set(PATCH_TARGETS) | {LOCALE_TEMPLATE, SOURCE_OUT}
    with tempfile.TemporaryFile() as snapshot:
        with path.open("rb") as source:
            require(tools["read_digest"](source, snapshot) == tools["ARCHIVE_HASH"], "PostgreSQL image digest differs")
        snapshot.seek(0)
        with tarfile.open(fileobj=snapshot, mode="r:") as archive:
            layer = tools["read_oci"](archive)[tools["NIX_LAYER"] - 1]
            name = tools["blob_name"](LAYER)
            require(layer["digest"] == LAYER and layer["mediaType"] == "application/vnd.oci.image.layer.v1.tar+gzip"
                    and archive.getmember(name).size == layer["size"], "Unexpected Nix source evidence layer")
            with tools["open_regular"](archive, name) as packed:
                require("sha256:" + tools["read_digest"](packed) == LAYER, "Nix layer digest differs")
                packed.seek(0)
                with tarfile.open(fileobj=packed, mode="r|gz") as store:
                    return find_members(store, expected, tools["path_parts"])


def find_members(store, expected, path_parts):
    selected_paths = {path_parts(path[1:]) for path in expected}
    ancestor_paths = {parts[:depth] for parts in selected_paths for depth in range(len(parts))}
    seen_ancestors = set()
    result = {}
    for member in store:
        parts = path_parts(member.name)
        if parts in ancestor_paths:
            require(parts not in seen_ancestors and member.isdir(), "Duplicate or non-directory archive ancestor")
            seen_ancestors.add(parts)
        if parts not in selected_paths:
            continue
        path = "/" + "/".join(parts)
        require(path not in result and member.isfile() and member.sparse is None and 0 < member.size <= 8192,
                "Duplicate or unsupported recipe archive member")
        with store.extractfile(member) as fp:
            data = fp.read()
        require(len(data) == member.size, "Incomplete recipe archive member")
        result[path] = data
    return result


def verify_recipe(members):
    require(SOURCE_OUT not in members and LOCALE_OUT not in members,
            "Image layer has an unexpected source archive or generated locale output")
    package_outputs, package_deps, package_inputs, package_env = parse_derivation(members[PACKAGE_DRV], DERIVATIONS[PACKAGE_DRV])
    attrs = json.loads(package_env["__json"])
    require(package_outputs["out"] == [PACKAGE, "", ""] and package_env["out"] == PACKAGE
            and attrs["pname"] == "postgresql" and attrs["version"] == "17.6" and attrs["src"] == SOURCE_OUT
            and package_deps[SOURCE_DRV] == package_deps[LOCALE_DRV] == ["out"]
            and attrs["patches"] == list(PATCH_TARGETS), "Unexpected PostgreSQL build recipe")
    post_patch = attrs["postPatch"].encode("utf-8")
    require(post_patch == b'# Hardcode the path to pgxs so pg_config returns the path in $out\n'
                          b'substituteInPlace "src/common/config_info.c" --subst-var out\n', "PostgreSQL postPatch differs")

    source_outputs, _, _, source_env = parse_derivation(members[SOURCE_DRV], DERIVATIONS[SOURCE_DRV])
    source = json.loads(source_env["__json"])
    mirror = "mirror://postgresql/source/v17.6/" + SOURCE_NAME
    sri = "sha256-" + b64encode(bytes.fromhex(SOURCE_SHA)).decode("ascii")
    require(source_outputs == {"out": [SOURCE_OUT, "sha256", SOURCE_SHA]} and source_env["out"] == SOURCE_OUT
            and source["name"] == SOURCE_NAME and source["outputHash"] == sri and source["outputHashMode"] == "flat"
            and source["urls"] == [mirror] and source["patches"] == [] and source["executable"] is False,
            "Unexpected fixed-output source recipe")

    locale_outputs, _, locale_inputs, locale_env = parse_derivation(members[LOCALE_DRV], DERIVATIONS[LOCALE_DRV])
    phase = locale_env["buildPhase"].encode("utf-8")
    template = members[LOCALE_TEMPLATE]
    require(locale_outputs == {"out": [LOCALE_OUT, "", ""]} and locale_env["out"] == LOCALE_OUT
            and locale_env["src"] == LOCALE_TEMPLATE and LOCALE_TEMPLATE in locale_inputs
            and sha256(phase).hexdigest() == "19ea35076f04b24ca69a7fb3d3252b6c8063fdc54e3e77c8270bb9cb7255b33e"
            and (b'substitute "$src" "$target" --replace-fail @locale@ ' + LOCALE_BINARY.encode()) in phase
            and sha256(template).hexdigest() == "55073f6bc9ae4f29880669ea3f322be63e65eb8a2d853f5662d3af8b14152e8d"
            and template.count(b"@locale@") == 1 and LOCALE_OUT not in package_inputs,
            "Unexpected generated locale template binding")
    generated = template.replace(b"@locale@", LOCALE_BINARY.encode())

    patches = []
    for path, (target, expected_digest) in PATCH_TARGETS.items():
        if path == LOCALE_OUT:
            data = generated
            origin = "literal_substitution_from_image_template"
        else:
            require(path in package_inputs, "Patch is absent from the package derivation inputs")
            data = members[path]
            origin = "regular_image_file"
        headers = [line.split(b"\t", 1)[0] for line in data.splitlines() if line.startswith((b"--- ", b"+++ "))]
        require(headers == [b"--- a/" + target.encode(), b"+++ b/" + target.encode()]
                and sha256(data).hexdigest() == expected_digest, "Patch file content or target differs")
        patches.append({"path": path, "target": target, "origin": origin, "sha256": expected_digest, "size": len(data)})
    return {"source_mirror": mirror, "source_store_output": SOURCE_OUT, "source_hash_mode": "flat", "source_sri": sri,
            "source_archive_in_image_layer": False, "generated_locale_output_in_image_layer": False,
            "patches": patches, "post_patch": {"target": "src/common/config_info.c", "action": post_patch.decode("utf-8"),
                                               "sha256": sha256(post_patch).hexdigest()},
            "locale_template": {"path": LOCALE_TEMPLATE, "sha256": sha256(template).hexdigest(), "size": len(template),
                                "replacement": LOCALE_BINARY, "build_phase_sha256": sha256(phase).hexdigest()}}


def release_notices(source, evidence, path_parts):
    sidecar = (evidence / (SOURCE_NAME + ".sha256")).read_bytes()
    raw = source.read_bytes()
    require(sha256(sidecar).hexdigest() == CHECKSUM_SHA and sidecar.decode("ascii").split() == [SOURCE_SHA, SOURCE_NAME]
            and sha256(raw).hexdigest() == SOURCE_SHA, "Published PostgreSQL release checksum differs")
    expected = {"/postgresql-17.6/" + name for name in NOTICES}
    with tarfile.open(fileobj=BytesIO(raw), mode="r:bz2") as archive:
        members = find_members(archive, expected, path_parts)
    result = {}
    for name, (filename, digest) in NOTICES.items():
        data = members["/postgresql-17.6/" + name]
        require(sha256(data).hexdigest() == digest and (evidence / "notices" / filename).read_bytes() == data,
                "Retained notice differs from the official source archive")
        result[name] = {"path": "notices/" + filename, "sha256": digest, "size": len(data)}
    return {"source_archive_sha256": SOURCE_SHA, "source_archive_size": len(raw), "checksum_sha256": CHECKSUM_SHA,
            "notice_files": result}


def verify(image, upstream, evidence):
    parent = evidence.parent
    tool = parent / "P0-05-postgres-nar-content" / "verify.py"
    source = tool.read_bytes()
    require(sha256(source).hexdigest() == NAR_TOOL, "Changed reviewed OCI/NAR helper")
    tools = {"__name__": "p0_reviewed_nar", "__file__": str(tool)}
    exec(compile(source, str(tool), "exec"), tools)
    ownership = tools["locked_json"](parent / "P0-05-postgres-binary-ownership" / "verification.json", OWNERSHIP)
    index = tools["locked_json"](parent / "P0-05-postgres-nix-closure" / "store-index.json", tools["STORE_INDEX"])
    elf = ownership["files"][PACKAGE + "/bin/postgres"]
    require(ownership["archive_sha256"] == tools["ARCHIVE_HASH"] and ownership["image_layer"] == LAYER
            and elf["owner_store_path"] == PACKAGE and elf["owner"]["version"] == "17.6"
            and index[PACKAGE]["deriver"] == PACKAGE_DRV and index[PACKAGE]["scanner_row"]["id"] == elf["owner"]["id"],
            "PostgreSQL derivation is not bound to the verified image owner")
    recipe = verify_recipe(image_members(image, tools))
    notices = release_notices(upstream, evidence, tools["path_parts"])
    return {"archive_sha256": tools["ARCHIVE_HASH"], "manifest": tools["MANIFEST"], "image_layer": LAYER,
            "owner_store_path": PACKAGE, "owner_elf_sha256": elf["sha256"], "owning_scanner_row": elf["owner"]["id"],
            "derivations": DERIVATIONS, "package_derivation": PACKAGE_DRV, "source_derivation": SOURCE_DRV,
            "locale_patch_derivation": LOCALE_DRV, "recipe": recipe, **notices}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    parser.add_argument("--upstream", required=True, type=Path)
    args = parser.parse_args()
    try:
        evidence = Path(__file__).resolve().parent
        print(json.dumps(verify(args.image, args.upstream, evidence), indent=2, sort_keys=True))
    except (OSError, KeyError, ValueError, SyntaxError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
