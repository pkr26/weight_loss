"""Resolve PostgreSQL source outputs using the authenticated direct closure."""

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


OWNER_TOOL = "5c051bb38b534be2cf0aa6f1b1764ec33c89ce544869fb663a0c93ad6ed4aefd"
DEPENDENCY_TOOL = "bd3486f25e9e8dfb87bd38f162dbaba09bc12867351521082209c1059e60d958"
DEPENDENCY_REPORT = "e4d704f9b0315e1a308a4a7390e3920bdbd0e015e7c376ad5edee468a30745c0"
DEPENDENCY_DOWNLOADS = "567b8a343f0af1ccb797cf21c725d41086200c491a038ff993e1aca4e391f6eb"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def owner_reader(evidence):
    path = evidence / "P0-05-postgres-cached-source-coordinates" / "verify.py"
    source = path.read_bytes()
    require(sha256(source).hexdigest() == OWNER_TOOL, "Changed reviewed owner source verifier")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), scope)
    return scope


def authenticated_dependencies(evidence, cache_scope, coord, tools, reader):
    scope = evidence / "P0-05-postgres-cached-dependencies"
    verify = cache_scope["load_reviewed"](scope / "verify.py", DEPENDENCY_TOOL)
    survey = cache_scope["load_reviewed"](evidence / "P0-05-postgres-missing-dependencies" / "discover.py", verify["SURVEY_TOOL"])
    transport = survey["reviewed_transport"](evidence)
    nar = cache_scope["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache_scope["NAR_TOOL"])
    candidates = verify["frozen_candidates"](evidence, cache_scope, survey, transport)
    expected = tools["locked_json"](scope / "verification.json", DEPENDENCY_REPORT)
    with gzip.open(scope / "downloads.json.gz", "rb") as source:
        raw = source.read(2 * cache_scope["MAX_RECEIPT"] + 1)
    require(len(raw) <= 2 * cache_scope["MAX_RECEIPT"]
            and sha256(raw).hexdigest() == DEPENDENCY_DOWNLOADS == expected["download_observations_sha256"],
            "Changed verified dependency download receipt")
    archive = cache_scope["decode_receipt"](raw)
    cache_scope["verified_signatures"](candidates, evidence / "P0-05-postgres-cached-recipes" / "check-signatures.swift")
    rows = verify["verify_results"](candidates, archive, cache_scope, transport, coord, reader, nar["NarReader"])
    require(rows == expected["recipes"] and len(rows) == 52 and all(row["state"] == "recipe_verified" for row in rows.values()),
            "Verified dependency recipe replay differs")
    bodies = {row["store_path"]: b64decode(row["compressed_base64"], validate=True) for row in archive["observations"]}
    return {path: cache_scope["extract_recipe"](bodies[path], spec, nar["NarReader"]) for path, spec in candidates.items()}


def extend_direct_closure(combined, verified, recovered_rows, image_paths, registry):
    expected = {path for row in recovered_rows.values() for path in row.get("uninspected_dependencies", ())}
    require(len(combined) == 5872 and len(verified) == 52 and verified.keys() == expected
            and not verified.keys() & (combined.keys() | image_paths | registry.keys()),
            "Direct dependency recipes differ from the unresolved inventory")
    return combined | verified


def fixed_identities(rows, states):
    identities = {}
    for row in rows.values():
        for source in (item for item in row["sources"] if item["state"] in states):
            path = source["path"]
            content = (source["hash_mode"], source["sha256"])
            require(identities.setdefault(path, content) == content, "Fixed source path has conflicting content claims")
    return identities


def verify_sources(image, evidence):
    existing = owner_reader(evidence)
    cache = existing["read_reviewed"](evidence / "P0-05-postgres-cached-recipes" / "verify.py", existing["CACHED_TOOL"])
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    tools = coord["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = coord["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    closure = evidence / "P0-05-postgres-nix-closure"
    binding = tools["locked_json"](closure / "binding.json", tools["BINDING"])
    index = tools["locked_json"](closure / "store-index.json", tools["STORE_INDEX"])
    scanner = tools["locked_json"](evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", coord["SCANNER"])
    registry, image_files, image_paths = coord["read_image"](image, binding, tools)
    owners = coord["owner_rows"](scanner, index, registry)
    owner_files, cached_owners = existing["recovered_recipes"](evidence, cache, coord, tools, reader)
    combined = existing["checked_union"](registry, image_files, owner_files, image_paths)
    selected = existing["recovered_owners"](owners, cached_owners)
    dependencies = authenticated_dependencies(evidence, cache, coord, tools, reader)

    @lru_cache(maxsize=None)
    def parse(term):
        return coord["parse_recipe"](term, reader)

    original = coord["source_inventory"](selected, combined, image_paths, parse)
    final_files = extend_direct_closure(combined, dependencies, original, image_paths, registry)
    resolved = coord["source_inventory"](selected, final_files, image_paths, parse)
    for key, owner in resolved.items():
        require({source["path"] for source in original[key]["sources"]} == {source["path"] for source in owner["sources"]},
                "Source declarations changed after dependency binding")
    origins = {"fixed_source_coordinates"}
    with_hashes = origins | {"fixed_hash_without_safe_origin"}
    previous = fixed_identities(transport["coordinates"](evidence)["owners"], origins)
    fixed = fixed_identities(resolved, origins)
    hashed = fixed_identities(resolved, with_hashes)
    shared = fixed.keys() & previous.keys()
    shared_hashes = hashed.keys() & previous.keys()
    require(all(hashed[path] == previous[path] for path in shared_hashes), "Recovered source conflicts with reviewed coordinates")
    sources = [source for owner in resolved.values() for source in owner["sources"]]
    return {"archive_sha256": tools["ARCHIVE_HASH"], "dependency_report_sha256": DEPENDENCY_REPORT,
            "image_derivations": len(image_files), "cached_owner_derivations": len(owner_files),
            "cached_direct_derivations": len(dependencies), "combined_derivations": len(final_files), "owner_count": len(resolved),
            "owner_states": dict(Counter(row["state"] for row in resolved.values())),
            "source_states": dict(Counter(source["state"] for source in sources)),
            "remaining_uninspected_paths": sorted({path for row in resolved.values() for path in row.get("uninspected_dependencies", ())}),
            "copy_layer_source_associations": sum(source["present_in_copy_layer"] for source in sources),
            "distinct_fixed_output_modes": dict(Counter(mode for mode, _ in fixed.values())),
            "distinct_fixed_outputs": len(fixed), "prior_fixed_output_paths": sorted(shared),
            "new_fixed_output_paths": sorted(fixed.keys() - previous.keys()), "fixed_hash_output_count": len(hashed),
            "prior_matching_hash_output_paths": sorted(shared_hashes), "unconfirmed_origin_paths": sorted(hashed.keys() - fixed.keys()),
            "owners": resolved}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify_sources(args.image, Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, sqlite3.Error, tarfile.TarError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
