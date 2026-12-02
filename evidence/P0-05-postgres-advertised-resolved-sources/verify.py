"""Reconcile PostgreSQL advertised candidate source coordinates with verified direct recipes."""

import argparse
from base64 import b64decode
from collections import Counter, defaultdict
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


COORDINATES = "f3930e61f39d8556cf0be9b04b44cefc30e4b5b81341b1ef4212b1895c62d640"
COORDINATE_REPORT = "39b353b36df4e7502284d19ef2c79dccdf5679457018efc609e7615fdd7fc26e"
DIRECT_TOOL = "6f4b866ae2fa494c648e821ed9fbb6ee7eae3f6f87af3644fe628d2f04c1639f"
DIRECT_REPORT = "1a713b8d7598bb11e9c0d65bbd14bc353647316d941e8351f1cd96ab4c8c36cb"
DOWNLOADS = "201b797534b68cd0d1099243c971287a75fa13d76ce9aba425a0d315c83de197"
DOWNLOADS_BYTES = 339819
DOWNLOADS_GZIP = "e4afcf9cd44b043c4b8acccacd7f9d95c10c3d18f0606726fa2d8f6758420bff"
DOWNLOADS_GZIP_BYTES = 200740
PRIOR_SOURCE_REPORT = "58b68fe3f4483b30c6d465b554d44d195eccf30f0d2dd9cdeb49a81449aadcfd"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def coordinate_verifier(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == COORDINATES, "Reviewed coordinate verifier differs")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def archived_downloads(path):
    with path.open("rb") as source:
        compressed = source.read(DOWNLOADS_GZIP_BYTES + 1)
    require(len(compressed) == DOWNLOADS_GZIP_BYTES and sha256(compressed).hexdigest() == DOWNLOADS_GZIP,
            "Changed direct recipe download container")
    with gzip.GzipFile(fileobj=BytesIO(compressed), mode="rb") as source:
        raw = source.read(DOWNLOADS_BYTES + 1)
    require(len(raw) == DOWNLOADS_BYTES and sha256(raw).hexdigest() == DOWNLOADS, "Changed direct recipe download bytes")
    return raw


def direct_recipes(evidence, cache, coord, image_tools, reader, transport):
    package = evidence / "P0-05-postgres-advertised-dependency-bytes"
    direct = cache["load_reviewed"](package / "verify.py", DIRECT_TOOL)
    recipe = direct["pinned_module"](evidence / "P0-05-postgres-advertised-recipe-bytes" / "verify.py")
    lookup_dir = evidence / "P0-05-postgres-advertised-dependency-cache"
    survey = cache["load_reviewed"](lookup_dir / "discover.py", direct["SURVEY_TOOL"])
    response = survey["response_reader"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py")
    nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
    dependency = cache["load_reviewed"](evidence / "P0-05-postgres-cached-dependencies" / "verify.py", recipe["DEPENDENCIES"])
    survey_report = direct["read_lookup"](lookup_dir / "observations.json.gz", cache["decode_receipt"])
    specifications = direct["candidates"](evidence, survey, survey_report, cache, transport, response)
    retained = image_tools["locked_json"](package / "verification.json", DIRECT_REPORT)
    downloads = cache["decode_receipt"](archived_downloads(package / "downloads.json.gz"))
    cache["verified_signatures"](specifications, evidence / "P0-05-postgres-cached-recipes" / "check-signatures.swift")
    rows = direct["verify_results"](specifications, downloads, cache, transport, recipe, response, coord, reader, nar, dependency)
    require(retained["download_receipt_sha256"] == DOWNLOADS and rows == retained["recipes"]
            and len(rows) == 126 and all(row["state"] == "recipe_verified" for row in rows.values()), "Direct dependency replay differs")
    bodies = {row["store_path"]: b64decode(row["compressed_base64"], validate=True) for row in downloads["observations"]}
    extracted = {path: cache["extract_recipe"](bodies[path], spec, nar["NarReader"]) for path, spec in specifications.items()}
    return extracted, rows


def extend_corpus(previous, added, registry, image_paths, earlier, direct_rows):
    expectations = defaultdict(list)
    for identifier, row in sorted(earlier["owners"].items()):
        for path in row["uninspected_direct_dependencies"]:
            expectations[path].append({"owner_id": identifier, "store_path": row["store_path"],
                                       "advertised_recipe": row["advertised_recipe"]})
    additions = added.keys()
    require(len(previous) == 5964 and len(additions) == 126 and additions == direct_rows.keys() == expectations.keys()
            and earlier["missing_direct_dependencies"] == sorted(additions)
            and earlier["present_uninspected_direct_dependencies"] == []
            and not additions & (previous.keys() | registry.keys() | image_paths)
            and sum(map(len, expectations.values())) == 243
            and all(values == direct_rows[path]["candidate_owners"] for path, values in expectations.items())
            and all(row["state"] == "recipe_verified" and row["recipe_bytes"] == len(added[path])
                    and row["recipe_sha256"] == sha256(added[path]).hexdigest() for path, row in direct_rows.items()),
            "Verified direct dependency union differs")
    return previous | added


def reconcile_sources(earlier, associations, rows):
    require(earlier["owners"].keys() == associations.keys() == rows.keys() and len(rows) == 41,
            "Resolved source owner inventory differs")
    records = {}
    for identifier, item in rows.items():
        previous = earlier["owners"][identifier]
        association = associations[identifier]
        require(item["deriver"] == association["advertised_recipe"] and item["deriver_sha256"] == association["advertised_recipe_sha256"]
                and all(previous[key] == value for key, value in association.items()) and association["registered_deriver"] is None
                and all(previous[key] == item[key] for key in ("id", "name", "version", "store_path", "active_profile", "registered_nar_hash"))
                and previous["active_profile"] is True and item["active_profile"] is True,
                "Candidate owner or recipe differs after direct dependency verification")
        require(all(type(source["present_in_copy_layer"]) is bool for source in previous["candidate_sources"] + item["sources"]),
                "Candidate source image membership must be Boolean")
        original_sources = {(source["path"], source["present_in_copy_layer"]) for source in previous["candidate_sources"]}
        final_sources = {(source["path"], source["present_in_copy_layer"]) for source in item["sources"]}
        require(len(original_sources) == len(previous["candidate_sources"]) == len(final_sources) == len(item["sources"])
                and original_sources == final_sources, "Candidate declared source inventory changed")
        records[identifier] = {**previous, "candidate_sources": item["sources"], "candidate_source_state": item["state"],
                               "uninspected_direct_dependencies": item.get("uninspected_dependencies", [])}
    return records


def compare_fixed_candidates(current, prior, resolved):
    states = {"fixed_source_coordinates", "fixed_hash_without_safe_origin"}
    existing = resolved["fixed_identities"](prior, states)
    declared = resolved["fixed_identities"](current, states)
    shared = declared.keys() & existing.keys()
    require(all(declared[path] == existing[path] for path in shared), "Candidate source conflicts with a reviewed source content identity")
    usable = resolved["fixed_identities"](current, {"fixed_source_coordinates"})
    prior_usable = resolved["fixed_identities"](prior, {"fixed_source_coordinates"})
    return {"shared_fixed_identity_paths": sorted(shared), "new_usable_candidate_paths": sorted(usable.keys() - prior_usable.keys()),
            "usable_fixed_candidate_path_count": len(usable), "fixed_hash_candidate_path_count": len(declared),
            "hash_only_candidate_paths": sorted(declared.keys() - usable.keys())}


def verify(archive, evidence):
    coordinate_dir = evidence / "P0-05-postgres-advertised-source-coordinates"
    candidate = coordinate_verifier(coordinate_dir / "verify.py")
    prior_dir = evidence / "P0-05-postgres-resolved-cache-sources"
    resolved = candidate["reviewed_module"](prior_dir / "verify.py", candidate["RESOLVED"])
    owner = resolved["owner_reader"](evidence)
    cache = owner["read_reviewed"](evidence / "P0-05-postgres-cached-recipes" / "verify.py", owner["CACHED_TOOL"])
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    image = cache["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    locked = image["locked_json"]
    closure = evidence / "P0-05-postgres-nix-closure"
    binding = locked(closure / "binding.json", image["BINDING"])
    index = locked(closure / "store-index.json", image["STORE_INDEX"])
    scanner = locked(evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", coord["SCANNER"])
    registry, original, image_paths = coord["read_image"](archive, binding, image)
    cached, _ = owner["recovered_recipes"](evidence, cache, coord, image, reader)
    initial = owner["checked_union"](registry, original, cached, image_paths)
    prerequisites = resolved["authenticated_dependencies"](evidence, cache, coord, image, reader)
    partial = locked(evidence / "P0-05-postgres-cached-source-coordinates" / "verification.json", candidate["PARTIAL"])
    earlier_corpus = resolved["extend_direct_closure"](initial, prerequisites, partial["owners"], image_paths, registry)
    advertised, recipe_rows = candidate["advertised_recipes"](evidence, cache, transport, coord, reader, image)
    require(len(earlier_corpus) == 5924 and len(advertised) == 40
            and not advertised.keys() & (earlier_corpus.keys() | image_paths | registry.keys()), "Advertised recipe corpus differs")
    earlier = locked(coordinate_dir / "verification.json", COORDINATE_REPORT)
    direct, direct_rows = direct_recipes(evidence, cache, coord, image, reader, transport)
    inventory = extend_corpus(earlier_corpus | advertised, direct, registry, image_paths, earlier, direct_rows)
    owners = coord["owner_rows"](scanner, index, registry)
    unresolved = locked(evidence / "P0-05-postgres-unresolved-owner-index" / "verification.json", candidate["UNRESOLVED_INDEX"])
    selected, associations = candidate["candidate_owners"](owners, unresolved, recipe_rows)

    @lru_cache(maxsize=None)
    def parse(term):
        return coord["parse_recipe"](term, reader)

    rows = coord["source_inventory"](selected, inventory, image_paths, parse)
    records = reconcile_sources(earlier, associations, rows)
    sources = [source for item in records.values() for source in item["candidate_sources"]]
    unresolved_paths = {path for item in records.values() for path in item["uninspected_direct_dependencies"]}
    original_sources = transport["coordinates"](evidence)["owners"]
    recovered_sources = locked(prior_dir / "verification.json", PRIOR_SOURCE_REPORT)["owners"]
    prior = {("original", key): row for key, row in original_sources.items()}
    prior.update({("recovered", key): row for key, row in recovered_sources.items()})
    fixed = compare_fixed_candidates(rows, prior, resolved)
    return {"image_sha256": image["ARCHIVE_HASH"], "prior_trace_sha256": COORDINATE_REPORT, "direct_recipe_report_sha256": DIRECT_REPORT,
            "recipe_count": len(inventory), "owner_count": len(records),
            "candidate_owner_states": dict(Counter(row["candidate_source_state"] for row in records.values())),
            "candidate_source_states": dict(Counter(source["state"] for source in sources)),
            "uninspected_direct_dependencies": sorted(unresolved_paths), "declared_source_path_count": len({source["path"] for source in sources}),
            "owners": records, **fixed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.image, Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, sqlite3.Error, tarfile.TarError, subprocess.TimeoutExpired, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
