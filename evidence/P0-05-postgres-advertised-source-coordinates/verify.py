"""Trace source declarations for authenticated advertised PostgreSQL recipes."""

import argparse
from base64 import b64decode
from collections import Counter
from functools import lru_cache
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import subprocess
import tarfile
import zlib


RESOLVED = "94509292c18a5a723587c3fdb730806c3dfe16479a5c033142a9bb5a07bc9490"
ADVERTISED = "073558dd89715da3b1e4f42800927ac3bfefd2a89e8f58be3e1e3d55babc1f7d"
ADVERTISED_REPORT = "57df23ad19179ede716dc614e8c0bfcb6fa96f51feeb6181e684c0b0f0f7dde8"
DOWNLOADS = "a641aacde9f7bcbaa73013f868f2bb15aad1f425b6ff050b80f50a4e5df71efd"
DOWNLOADS_BYTES = 113223
DOWNLOADS_GZIP = "00136c64ee1fe0ce14144bd68308b846ef1188f41f3b62f21c4890b893cea2e8"
DOWNLOADS_GZIP_BYTES = 68436
PARTIAL = "9e8ded0328acdb3b4dfbea22a4987c6139ae0d55308c9f67b676c8e5df444a1a"
UNRESOLVED_INDEX = "32c5fde8fc09ada333cf0ec9c60f29859989f4128133a8c5f5bfd5d16063e58e"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed_module(path, digest):
    source = path.read_bytes()
    require(sha256(source).hexdigest() == digest, "Changed reviewed source-declaration verifier")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), scope)
    return scope


def archived_downloads(path):
    with path.open("rb") as source:
        compressed = source.read(DOWNLOADS_GZIP_BYTES + 1)
    require(len(compressed) == DOWNLOADS_GZIP_BYTES and sha256(compressed).hexdigest() == DOWNLOADS_GZIP,
            "Changed advertised recipe download container")
    with gzip.GzipFile(fileobj=BytesIO(compressed), mode="rb") as source:
        raw = source.read(DOWNLOADS_BYTES + 1)
    require(len(raw) == DOWNLOADS_BYTES and sha256(raw).hexdigest() == DOWNLOADS,
            "Changed advertised recipe download bytes")
    return raw


def advertised_recipes(evidence, cache, transport, coord, reader, image_tools):
    package = evidence / "P0-05-postgres-advertised-recipe-bytes"
    verifier = cache["load_reviewed"](package / "verify.py", ADVERTISED)
    lookup_dir = evidence / "P0-05-postgres-advertised-recipe-cache"
    lookup = cache["load_reviewed"](lookup_dir / "discover.py", verifier["LOOKUP"])
    response = lookup["reviewed_reader"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py")
    nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
    dependency = cache["load_reviewed"](evidence / "P0-05-postgres-cached-dependencies" / "verify.py", verifier["DEPENDENCIES"])
    scope = verifier["lookup_receipt"](lookup_dir / "observations.json.gz", cache["decode_receipt"])
    candidates, missing = verifier["candidates"](evidence, lookup, scope, cache, transport, response)
    expected = image_tools["locked_json"](package / "verification.json", ADVERTISED_REPORT)
    downloads = cache["decode_receipt"](archived_downloads(package / "downloads.json.gz"))
    cache["verified_signatures"](candidates, evidence / "P0-05-postgres-cached-recipes" / "check-signatures.swift")
    recipes = verifier["verify_results"](candidates, downloads, cache, transport, coord, reader, nar, dependency,
                                         response["valid_http_metadata"])
    require(expected["download_receipt_sha256"] == DOWNLOADS and recipes == expected["recipes"]
            and missing == expected["earlier_recipe_misses"] and len(missing) == 21
            and len(recipes) == 40 and all(row["state"] == "recipe_verified" for row in recipes.values()),
            "Advertised recipe replay differs")
    bodies = {row["store_path"]: b64decode(row["compressed_base64"], validate=True) for row in downloads["observations"]}
    extracted = {path: cache["extract_recipe"](bodies[path], item, nar["NarReader"]) for path, item in candidates.items()}
    return extracted, recipes


def candidate_owners(owners, earlier, recipes):
    by_path = {row["store_path"]: row for row in owners.values()}
    require(len(by_path) == len(owners) == 274 and len(recipes) == 40, "Image scanner or recipe inventory differs")
    selected = {}
    associations = {}
    for recipe, record in sorted(recipes.items()):
        require(record["state"] == "recipe_verified" and record["output_associations"].keys() == record["advertised_outputs"].keys(),
                "Advertised recipe output scope differs")
        for path, association in sorted(record["output_associations"].items()):
            owner = by_path[path]
            identifier = owner["id"]
            unresolved = earlier["owners"][identifier]
            declarations = association["matching_declarations"]
            require(identifier not in selected and path == unresolved["store_path"]
                    and owner["deriver"] is None and unresolved["deriver"] is None
                    and all(unresolved[key] == owner[key] for key in ("id", "name", "version"))
                    and unresolved["registry_state"] == "no_registered_deriver"
                    and unresolved["state"] == "no_matching_output_observed" and unresolved["observed_outputs"] == []
                    and owner["active_profile"] is True and unresolved["active_profile"] is True
                    and unresolved["registered_nar_hash"] == owner["registered_nar_hash"]
                    and association["state"] == "single_declaration" and len(declarations) == 1
                    and association["reported_by"] == record["advertised_outputs"][path]
                    and declarations[0]["hash_algorithm"] == declarations[0]["hash"] == "", "Unexpected advertised source owner")
            selected[identifier] = {**owner, "deriver": recipe}
            associations[identifier] = {"registered_deriver": owner["deriver"], "advertised_recipe": recipe,
                                        "advertised_recipe_sha256": record["recipe_sha256"],
                                        "output_declaration": declarations[0], "reported_by": association["reported_by"]}
    require(len(selected) == len(associations) == 41, "Advertised source owner inventory differs")
    return selected, associations


def coordinates(archive, evidence):
    resolved = reviewed_module(evidence / "P0-05-postgres-resolved-cache-sources" / "verify.py", RESOLVED)
    owners_reader = resolved["owner_reader"](evidence)
    cache = owners_reader["read_reviewed"](evidence / "P0-05-postgres-cached-recipes" / "verify.py", owners_reader["CACHED_TOOL"])
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    image_tools = cache["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    locked = image_tools["locked_json"]
    closure = evidence / "P0-05-postgres-nix-closure"
    binding = locked(closure / "binding.json", image_tools["BINDING"])
    index = locked(closure / "store-index.json", image_tools["STORE_INDEX"])
    scanner = locked(evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", coord["SCANNER"])
    registry, original, image_paths = coord["read_image"](archive, binding, image_tools)
    older, _ = owners_reader["recovered_recipes"](evidence, cache, coord, image_tools, reader)
    combined = owners_reader["checked_union"](registry, original, older, image_paths)
    prerequisites = resolved["authenticated_dependencies"](evidence, cache, coord, image_tools, reader)
    partial = locked(evidence / "P0-05-postgres-cached-source-coordinates" / "verification.json", PARTIAL)
    previous = resolved["extend_direct_closure"](combined, prerequisites, partial["owners"], image_paths, registry)
    advertised, recipe_report = advertised_recipes(evidence, cache, transport, coord, reader, image_tools)
    require(len(previous) == 5924 and len(advertised) == 40
            and not advertised.keys() & (previous.keys() | image_paths | registry.keys()), "Advertised recipe corpus overlaps")
    inventory = previous | advertised
    owners = coord["owner_rows"](scanner, index, registry)
    earlier = locked(evidence / "P0-05-postgres-unresolved-owner-index" / "verification.json", UNRESOLVED_INDEX)
    selected, associations = candidate_owners(owners, earlier, recipe_report)

    @lru_cache(maxsize=None)
    def parse(term):
        return coord["parse_recipe"](term, reader)

    rows = coord["source_inventory"](selected, inventory, image_paths, parse)
    incomplete = owners_reader["observed_source_candidates"](rows, inventory, parse, coord)
    records = {}
    for identifier, item in rows.items():
        association = associations[identifier]
        require(item["deriver"] == association["advertised_recipe"]
                and item["deriver_sha256"] == association["advertised_recipe_sha256"], "Candidate source recipe differs")
        records[identifier] = {**{key: item[key] for key in ("id", "name", "version", "store_path", "active_profile", "registered_nar_hash")},
                               **association, "candidate_source_state": item["state"], "candidate_sources": item["sources"],
                               "uninspected_direct_dependencies": item.get("uninspected_dependencies", [])}
    sources = [source for item in records.values() for source in item["candidate_sources"]]
    missing = {path for item in records.values() for path in item["uninspected_direct_dependencies"]}
    fixed = resolved["fixed_identities"](rows, {"fixed_source_coordinates"})
    return {"image_archive_sha256": image_tools["ARCHIVE_HASH"], "advertised_recipe_report_sha256": ADVERTISED_REPORT,
            "combined_recipe_count": len(inventory), "owner_count": len(records),
            "active_owner_count": sum(row["active_profile"] for row in records.values()),
            "candidate_owner_states": dict(Counter(row["candidate_source_state"] for row in records.values())),
            "candidate_source_states": dict(Counter(source["state"] for source in sources)),
            "distinct_declared_source_path_count": len({source["path"] for source in sources}),
            "distinct_fixed_candidate_paths": sorted(fixed),
            "missing_direct_dependencies": sorted(missing - inventory.keys()),
            "present_uninspected_direct_dependencies": sorted(missing & inventory.keys()),
            "partially_observed_fixed_candidates": incomplete, "owners": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(coordinates(args.image, Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, sqlite3.Error, tarfile.TarError, subprocess.TimeoutExpired, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
