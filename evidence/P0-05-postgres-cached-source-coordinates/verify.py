"""Resolve source coordinates for authenticated PostgreSQL package recipes."""

import argparse
from base64 import b64decode
from collections import Counter
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import tarfile


CACHED_TOOL = "2db506876ce91c056b32c8cc5a64fd34fb31dd0041f692a6cb0547498ceb222b"
CACHED_REPORT = "dd1c43aa7c04d78dc7e84ff7f1a2d207f7aecd740d77d73a1c23fb4d57d5f77d"
DOWNLOAD_REPORT = "63475affefde17c9029453338b95705e494ac65d272c37c8080f89c46a09a4ee"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_reviewed(path, digest):
    source = path.read_bytes()
    require(sha256(source).hexdigest() == digest, "Changed reviewed cached recipe verifier")
    namespace = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), namespace)
    return namespace


def recovered_recipes(evidence, cached, coord, tools, reader):
    package = evidence / "P0-05-postgres-cached-recipes"
    expected = tools["locked_json"](package / "verification.json", CACHED_REPORT)
    with gzip.open(package / "downloads.json.gz", "rb") as responses:
        raw = responses.read(cached["MAX_RECEIPT"] + 1)
    require(len(raw) <= cached["MAX_RECEIPT"] and sha256(raw).hexdigest() == DOWNLOAD_REPORT == expected["download_observations_sha256"],
            "Changed reviewed cached recipe bodies")
    receipt = cached["decode_receipt"](raw)
    transport = coord["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cached["DISCOVERY_TOOL"])
    nar = coord["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cached["NAR_TOOL"])
    candidates = cached["recipe_inventory"](evidence, transport)
    cached["verified_signatures"](candidates, package / "check-signatures.swift")
    rows = cached["verify_results"](candidates, receipt, transport, reader, nar["NarReader"])
    require(rows == expected["recipes"] and len(rows) == 25 and all(row["state"] == "recipe_verified" for row in rows.values()),
            "Cached recipe replay differs")
    bodies = {row["store_path"]: b64decode(row["compressed_base64"], validate=True) for row in receipt["observations"]}
    files = {path: cached["extract_recipe"](bodies[path], spec, nar["NarReader"]) for path, spec in candidates.items()}
    return files, rows


def recovered_owners(registry_owners, cached_rows):
    selected = {}
    for recipe, row in cached_rows.items():
        for item in row["owners"]:
            identifier = item["id"]
            owner = registry_owners[identifier]
            require(identifier not in selected and owner["active_profile"] is True and owner["deriver"] == recipe
                    and all(owner[field] == item[field] for field in ("id", "name", "version", "store_path")),
                    "Recovered recipe owner differs from the image registry")
            selected[identifier] = owner
    require(len(selected) == 38 and {owner["deriver"] for owner in selected.values()} == set(cached_rows),
            "Recovered owner inventory differs")
    return selected


def checked_union(registry, original, additions, image_paths):
    require(len(original) == 5847 and len(additions) == 25 and set(original) <= registry.keys() & image_paths
            and not additions.keys() & (registry.keys() | image_paths | original.keys()),
            "Cached derivation overlaps the locked image inventory")
    return original | additions


def observed_source_candidates(rows, derivations, parse, coord):
    result = []
    for identifier, owner in sorted(rows.items()):
        declared = {source["path"] for source in owner["sources"] if source["state"] == "source_dependencies_unresolved"}
        if not declared:
            continue
        _, dependencies, _, _ = parse(derivations[owner["deriver"]])
        for path, labels in sorted(dependencies.items()):
            if path not in derivations or path in owner["uninspected_dependencies"]:
                continue
            content = derivations[path]
            outputs, _, env, platform = parse(content)
            for label in sorted(labels):
                output = outputs[label]
                if output[0] not in declared:
                    continue
                try:
                    source = coord["fixed_source"](output, env)
                except (ValueError, TypeError):
                    continue
                if source["state"] == "fixed_source_coordinates":
                    result.append({"owner_id": identifier, "path": output[0], "source_deriver": path, "output": label,
                                   "source_deriver_sha256": sha256(content).hexdigest(), "platform": platform,
                                   "uninspected_sibling_count": len(owner["uninspected_dependencies"]),
                                   "coordinate_candidate": {key: value for key, value in source.items() if key != "state"}})
    return result


def verify(archive, evidence):
    cached = read_reviewed(evidence / "P0-05-postgres-cached-recipes" / "verify.py", CACHED_TOOL)
    coord = cached["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cached["COORD_TOOL"])
    tools = coord["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = coord["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    closure = evidence / "P0-05-postgres-nix-closure"
    binding = tools["locked_json"](closure / "binding.json", tools["BINDING"])
    index = tools["locked_json"](closure / "store-index.json", tools["STORE_INDEX"])
    scanner = tools["locked_json"](evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", coord["SCANNER"])
    registry, original, image_paths = coord["read_image"](archive, binding, tools)
    owners = coord["owner_rows"](scanner, index, registry)
    additions, cached_rows = recovered_recipes(evidence, cached, coord, tools, reader)
    combined = checked_union(registry, original, additions, image_paths)
    selected = recovered_owners(owners, cached_rows)

    @lru_cache(maxsize=None)
    def parse(term):
        return coord["parse_recipe"](term, reader)

    rows = coord["source_inventory"](selected, combined, image_paths, parse)
    sources = [source for owner in rows.values() for source in owner["sources"]]
    distinct_fixed = {source["path"] for source in sources if source["state"] == "fixed_source_coordinates"}
    uninspected = {path for owner in rows.values() for path in owner.get("uninspected_dependencies", ())}
    return {"image_sha256": tools["ARCHIVE_HASH"], "copy_layer": binding["store_layer"], "cache_report_sha256": CACHED_REPORT,
            "image_derivations": len(original), "cached_derivations": len(additions), "combined_derivations": len(combined),
            "owner_count": len(rows), "owner_states": dict(Counter(row["state"] for row in rows.values())),
            "source_states": dict(Counter(source["state"] for source in sources)), "distinct_fixed_sources": len(distinct_fixed),
            "distinct_declared_source_paths": len({source["path"] for source in sources}),
            "missing_dependency_paths": sorted(uninspected - combined.keys()),
            "present_uninspected_dependency_paths": sorted(uninspected & combined.keys()),
            "observed_fixed_source_candidates": observed_source_candidates(rows, combined, parse, coord), "owners": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.image, Path(__file__).resolve().parents[1]), indent=2, sort_keys=True))
    except (OSError, EOFError, ValueError, KeyError, sqlite3.Error, tarfile.TarError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
