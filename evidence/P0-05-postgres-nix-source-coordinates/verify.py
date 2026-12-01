"""Inventory declared immutable sources for the PostgreSQL image's Nix owners."""

import argparse
import ast
from base64 import b64encode
from collections import Counter
from contextlib import closing
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import tarfile
import tempfile
from urllib.parse import parse_qs, unquote, urlsplit


NAR_TOOL = "ac1da667e6b06ede063b16c1b406ee037aa93f7b8f9f3ad620fe95801978a4a2"
DERIVE_TOOL = "46f5630be38dc69427c80b32ded929f10742ab00a2042b8bc96188b34e0509b6"
SCANNER = "8ef627dba2cb57a04b3a7a6aeee568f4d46249e4dc5026bde41df3c39e5614fa"
DATABASE = ("nix", "var", "nix", "db", "db.sqlite")
STORE_ANCESTORS = {(), ("nix",), ("nix", "store"), ("nix", "var"), ("nix", "var", "nix"), ("nix", "var", "nix", "db")}
STORE_PATH = re.compile(r"/nix/store/[0-9abcdfghijklmnpqrsvwxyz]{32}-[A-Za-z0-9+._?=-]+")
HOST_LABEL = re.compile(r"[A-Za-z0-9](?:[-A-Za-z0-9]{0,61}[A-Za-z0-9])?")
PATH_CHARACTER = r"[A-Za-z0-9._~!$&'()*+,;=:@/-]"
URI_PATH = re.compile(rf"/(?:{PATH_CHARACTER}|%[0-9A-Fa-f]{{2}})*")
DECODED_PATH = re.compile(rf"/{PATH_CHARACTER}*")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_reviewed(path, digest):
    code = path.read_bytes()
    require(sha256(code).hexdigest() == digest, "Changed reviewed evidence reader")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(code, str(path), "exec"), module)
    return module


def read_registry(data, database):
    require(len(data) == database["size"] and sha256(data).hexdigest() == database["sha256"],
            "Nix registry bytes differ")
    with tempfile.TemporaryDirectory() as scratch:
        path = Path(scratch) / "registry.sqlite"
        path.write_bytes(data)
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as connection:
            require(connection.execute("PRAGMA quick_check").fetchall() == [("ok",)], "Nix registry integrity check failed")
            entries = connection.execute("SELECT path, hash, narSize, deriver FROM ValidPaths").fetchall()
    require(len(entries) == 6677 and len({row[0] for row in entries}) == len(entries), "Nix registry inventory differs")
    return {path: (digest, size, deriver or None) for path, digest, size, deriver in entries}


def collect_store(layer, path_parts, database):
    derivations = {}
    registry = None
    ancestors = set()
    store_paths = set()
    for member in layer:
        parts = path_parts(member.name)
        if parts in STORE_ANCESTORS:
            require(parts not in ancestors and member.isdir(), "Duplicate or non-directory registry archive ancestor")
            ancestors.add(parts)
        if parts == DATABASE:
            require(registry is None and member.isfile() and member.sparse is None and member.size == database["size"],
                    "Duplicate or unsupported Nix registry archive member")
            with layer.extractfile(member) as source:
                registry = read_registry(source.read(), database)
        elif len(parts) == 3 and parts[:2] == ("nix", "store"):
            name = "/" + "/".join(parts)
            require(name not in store_paths, "Duplicate Nix store output")
            store_paths.add(name)
            if not name.endswith(".drv"):
                continue
            require(member.isfile() and member.sparse is None
                    and 0 < member.size <= 2 * 1024 * 1024, "Duplicate or unsupported Nix derivation archive member")
            with layer.extractfile(member) as source:
                data = source.read()
            require(len(data) == member.size, "Incomplete Nix derivation archive member")
            derivations[name] = data
    require(registry is not None, "Nix registry missing from copy layer")
    require(store_paths == set(registry) | {"/nix/store/.links"}, "Nix copy layer paths differ from the registry")
    require(set(derivations) == {path for path in registry if path.endswith(".drv")} and len(derivations) == 5847,
            "Registered derivation archive inventory differs")
    return registry, derivations, store_paths


def read_image(archive, binding, tools):
    layers_expected = [row for row in binding["image_evidence_members"] if row["path"] == "/".join(DATABASE)
                       and row["layer"] == tools["NIX_LAYER"] and row["kind"] == "0"]
    require(len(layers_expected) == 1, "Nix registry binding differs")
    with tempfile.TemporaryFile() as snapshot:
        with archive.open("rb") as source:
            require(tools["read_digest"](source, snapshot) == tools["ARCHIVE_HASH"], "Unexpected PostgreSQL archive")
        snapshot.seek(0)
        with tarfile.open(fileobj=snapshot, mode="r:") as outer:
            layer = tools["read_oci"](outer)[tools["NIX_LAYER"] - 1]
            name = tools["blob_name"](layer["digest"])
            require(layer["digest"] == binding["store_layer"]
                    and layer["mediaType"] == "application/vnd.oci.image.layer.v1.tar+gzip"
                    and outer.getmember(name).size == layer["size"], "Nix copy layer descriptor differs")
            with tools["open_regular"](outer, name) as source:
                require("sha256:" + tools["read_digest"](source) == layer["digest"], "Nix copy layer digest differs")
                source.seek(0)
                with tarfile.open(fileobj=source, mode="r|gz") as inner:
                    return collect_store(inner, tools["path_parts"], layers_expected[0])


def owner_rows(normalized, index, registry):
    scanner = {row["id"]: row for row in normalized if row["type"] == "nix"}
    require(len(normalized) == 326 and len(scanner) == 274, "Nix scanner row inventory differs")
    owners = {}
    for path, entry in index.items():
        original = entry.get("scanner_row")
        if original is None:
            continue
        row = scanner[original["id"]]
        purl = urlsplit(row["purl"])
        qualifiers = parse_qs(purl.query, keep_blank_values=True, strict_parsing=True)
        package_path = "nix/" + row["name"] + ("@" + row["version"] if row["version"] else "")
        deriver = entry["deriver"]
        drv_qualifier = [deriver.rsplit("/", 1)[-1]] if deriver else None
        require(original["id"] not in owners and original["name"] == row["name"] and original["version"] == row["version"]
                and purl.scheme == "pkg" and not purl.netloc and not purl.fragment
                and unquote(purl.path, errors="strict") == package_path
                and qualifiers.get("outputhash") == [entry["nar_hash"]] and qualifiers.get("drvpath") == drv_qualifier
                and registry[path] == (entry["nar_hash"], entry["nar_size"], deriver),
                "Nix scanner owner differs from the actual image registry")
        owners[original["id"]] = {**row, "store_path": path, "active_profile": entry["active_profile"],
                                  "deriver": entry["deriver"], "registered_nar_hash": entry["nar_hash"]}
    require(owners.keys() == scanner.keys() and sum(row["active_profile"] for row in owners.values()) == 210,
            "Nix owner rows or active closure differ")
    return owners


def attributes(env):
    if "__json" not in env:
        return env
    def unique_fields(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate structured Nix attribute")
        return result

    result = json.loads(env["__json"], object_pairs_hook=unique_fields)
    require(isinstance(result, dict), "Malformed structured Nix attributes")
    return result


def declared_paths(attrs):
    paths = []
    for key in ("src", "srcs"):
        item = attrs.get(key)
        if item is None or item == "":
            continue
        if isinstance(item, str):
            item = item.split()
        require(isinstance(item, list) and all(isinstance(value, str) and STORE_PATH.fullmatch(value) for value in item),
                "Unrecognized source path declaration")
        paths.extend(item)
    return list(dict.fromkeys(paths))


def usable_origin(url):
    if not isinstance(url, str) or not re.fullmatch(r"[!-~]{1,1024}", url):
        return False
    try:
        value = urlsplit(url)
        host = value.hostname or ""
        if value.scheme not in {"https", "mirror"} or len(host) > 253 or not all(HOST_LABEL.fullmatch(x) for x in host.split(".")):
            return False
        port = value.port
        authority = host if port is None else f"{host}:{port}"
        if value.netloc.lower() != authority or (port is not None and (value.scheme == "mirror" or port == 0)):
            return False
        if value.username is not None or value.password is not None or "?" in url or "#" in url:
            return False
        if value.scheme == "https" and ("." not in host or not host.rsplit(".", 1)[-1].isalpha()
                or host.endswith((".local", ".localhost", ".internal"))):
            return False
        return URI_PATH.fullmatch(value.path) is not None and DECODED_PATH.fullmatch(unquote(value.path, errors="strict")) is not None
    except ValueError:
        return False


def fixed_source(output, env):
    _, algorithm, digest = output
    if algorithm not in {"sha256", "r:sha256"} or not re.fullmatch(r"[0-9a-f]{64}", digest):
        return {"state": "no_supported_fixed_hash"}
    attrs = attributes(env)
    wanted = "flat" if algorithm == "sha256" else "recursive"
    digest_sri = "sha256-" + b64encode(bytes.fromhex(digest)).decode("ascii")
    hash_input = attrs.get("outputHash")
    mode_input = attrs.get("outputHashMode")
    allowed_modes = (None, "flat") if wanted == "flat" else (None, "recursive", "nar")
    if mode_input not in allowed_modes or attrs.get("outputHashAlgo") not in (None, "", "sha256"):
        return {"state": "fixed_hash_metadata_unresolved"}
    if hash_input not in (digest, "sha256:" + digest, digest_sri):
        return {"state": "fixed_hash_metadata_unresolved"}
    declared = [attrs[key] for key in ("url", "urls") if key in attrs]
    origins = [item.split() if isinstance(item, str) else item for item in declared]
    if (not origins or any(not isinstance(item, list) or not item or not all(map(usable_origin, item)) for item in origins)
            or any(item != origins[0] for item in origins[1:])):
        return {"state": "fixed_hash_without_safe_origin", "hash_mode": wanted, "sha256": digest}
    record = {"state": "fixed_source_coordinates", "hash_mode": wanted, "sha256": digest, "urls": origins[0]}
    revision = attrs.get("rev")
    if isinstance(revision, str) and re.fullmatch(r"[A-Za-z0-9_./+-]{1,160}", revision):
        record["revision"] = revision
    action = attrs.get("postFetch")
    if isinstance(action, str) and action:
        record["post_fetch_sha256"] = sha256(action.encode()).hexdigest()
    for key, label in (("stripRoot", "strip_root"), ("downloadToTemp", "download_to_temp")):
        if type(attrs.get(key)) is bool:
            record[label] = attrs[key]
    return record


def parse_recipe(content, prior_reader):
    call = ast.parse(content.decode("utf-8"), mode="eval").body
    require(isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "Derive"
            and len(call.args) == 7 and not call.keywords, "Unsupported derivation term")
    outputs, deps, sources, system, builder, args, env = (ast.literal_eval(node) for node in call.args)
    string_list = prior_reader["string_list"]
    require(isinstance(builder, str) and ((system == "aarch64-linux" and builder.startswith("/nix/store/"))
            or (system == "builtin" and builder == "builtin:fetchurl"))
            and string_list(sources) and string_list(args), "Unsupported derivation platform or builder")
    require(isinstance(outputs, list) and all(isinstance(row, tuple) and len(row) == 4 and string_list(list(row)) for row in outputs)
            and isinstance(deps, list) and all(isinstance(row, tuple) and len(row) == 2 and isinstance(row[0], str)
                                               and STORE_PATH.fullmatch(row[0]) and row[0].endswith(".drv")
                                               and string_list(row[1]) and len(set(row[1])) == len(row[1]) for row in deps)
            and isinstance(env, list) and all(isinstance(row, tuple) and len(row) == 2 and string_list(list(row)) for row in env),
            "Unexpected derivation fields")
    spec_pairs = prior_reader["spec_pairs"]
    return spec_pairs((name, [value, algo, digest]) for name, value, algo, digest in outputs), spec_pairs(deps), spec_pairs(env), system


def source_inventory(owners, derivations, store_paths, parser):
    @lru_cache(maxsize=None)
    def load(drv):
        content = derivations.get(drv)
        if content is None:
            return None
        try:
            return parser(content)
        except (ValueError, SyntaxError, TypeError):
            return None

    results = {}
    for identifier, owner in sorted(owners.items()):
        drv = owner["deriver"]
        entry = results[identifier] = {**owner, "sources": []}
        if drv is None:
            entry["state"] = "no_registered_deriver"
            continue
        if drv not in derivations:
            entry["state"] = "registered_deriver_absent"
            continue
        package = load(drv)
        if package is None:
            entry["state"] = "unsupported_registered_deriver"
            continue
        outputs, dependencies, env, _ = package
        entry["deriver_sha256"] = sha256(derivations[drv]).hexdigest()
        if sum(output[0] == owner["store_path"] for output in outputs.values()) != 1:
            entry["state"] = "registered_output_unconfirmed"
            continue
        try:
            paths = declared_paths(attributes(env))
        except (ValueError, TypeError):
            entry["state"] = "source_declaration_unrecognized"
            continue
        if not paths:
            entry["state"] = "no_declared_source"
            continue
        candidates = {}
        unresolved = []
        for dependency, labels in dependencies.items():
            parsed = load(dependency)
            if parsed is None or any(label not in parsed[0] or not STORE_PATH.fullmatch(parsed[0][label][0]) for label in labels):
                unresolved.append(dependency)
                continue
            for label in labels:
                value = parsed[0][label]
                if value[0] in paths:
                    candidates.setdefault(value[0], []).append((dependency, label, value, parsed[2], parsed[3]))
        if unresolved:
            entry["uninspected_dependencies"] = sorted(unresolved)
        for path in paths:
            matches = candidates.get(path, [])
            presence = {"path": path, "present_in_copy_layer": path in store_paths}
            if unresolved:
                entry["sources"].append({**presence, "state": "source_dependencies_unresolved"})
                continue
            if len(matches) != 1:
                entry["sources"].append({**presence, "state": "source_derivation_absent_or_ambiguous"})
                continue
            dependency, label, output, source_env, system = matches[0]
            try:
                source = fixed_source(output, source_env)
            except (ValueError, TypeError):
                source = {"state": "fixed_hash_metadata_unresolved"}
            entry["sources"].append({**presence, "deriver": dependency, "output": label, "platform": system,
                                     "deriver_sha256": sha256(derivations[dependency]).hexdigest(), **source})
        count = sum(source["state"] == "fixed_source_coordinates" for source in entry["sources"])
        entry["state"] = "fixed_source_coordinates" if count == len(paths) else (
            "partial_source_coordinates" if count else "declared_sources_unresolved")
    return results


def verify(archive, evidence):
    tools = load_reviewed(evidence / "P0-05-postgres-nar-content" / "verify.py", NAR_TOOL)
    reader = load_reviewed(evidence / "P0-05-postgres-server-source-notice" / "verify.py", DERIVE_TOOL)
    scanner = tools["locked_json"](evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", SCANNER)
    closure = evidence / "P0-05-postgres-nix-closure"
    index = tools["locked_json"](closure / "store-index.json", tools["STORE_INDEX"])
    binding = tools["locked_json"](closure / "binding.json", tools["BINDING"])
    registry, derivations, paths = read_image(archive, binding, tools)
    owners = owner_rows(scanner, index, registry)
    rows = source_inventory(owners, derivations, paths, lambda content: parse_recipe(content, reader))
    return {"archive_sha256": tools["ARCHIVE_HASH"], "manifest": tools["MANIFEST"], "copy_layer": binding["store_layer"],
            "registered_derivations": len(derivations), "scanner_rows": len(rows),
            "state_counts": dict(Counter(row["state"] for row in rows.values())),
            "active_state_counts": dict(Counter(row["state"] for row in rows.values() if row["active_profile"])),
            "distinct_fixed_sources": len({source["deriver"] for row in rows.values()
                                           for source in row["sources"] if source["state"] == "fixed_source_coordinates"}),
            "owners": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = verify(args.archive, Path(__file__).resolve().parents[1])
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, KeyError, ValueError, sqlite3.Error, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
