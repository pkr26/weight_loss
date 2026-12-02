"""Refresh the output observations for the same 178 PostgreSQL scanner owners."""

import argparse
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sqlite3
import subprocess
import tarfile
import zlib


BASE_TOOL = "d1d4c58c187abb9f06ec092dc901e69294d7e47755f10522354e1db21da88ae6"
BASE_REPORT = "32c5fde8fc09ada333cf0ec9c60f29859989f4128133a8c5f5bfd5d16063e58e"
EXTENDED_TOOL = "1313f886ae680fa17ab791f1904e599eaf892dc50af638b75a6d9644854a6496"
EXTENDED_REPORT = "d7f06a35daae4ea5520af2a25d3cf8da86e09bb4f1f8309f344aa179a02ce369"
NSS_TOOL = "117a1e1363bfbbd30a0868a69b6bfe2cbc62a06133bb6863623d9e06dae6e504"
NSS_REPORT = "8b3d1d26abf81e3ce388c179aea03daeeec968ef328b21b7798224d60a6c6d69"
NOTICE_TOOL = "054ae20810b2cc70344a484ad7b43c32c60c2f100eceb730fde0f6af00d5628c"
NOTICE_REPORT = "2e0cc99a1195e5255e2b1f86cd237e2f60fec6f6568ca3ff1c57c4c3748f7d55"
ORIGINAL_GROUPS = {"locked_image": 5847, "cached_owner": 25, "cached_direct_dependency": 52}
NEW_GROUPS = {"advertised_candidate": 40, "advertised_direct_dependency": 126, "nss_fixed_source": 1}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed(evidence, component, digest):
    path = evidence / component / "verify.py"
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, f"Changed reviewed verifier for {component}")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(data, str(path), "exec"), scope)
    return scope


def nss_recipe(evidence, cache, coord, reader, image):
    package = evidence / "P0-05-postgres-nss-source-recipe"
    tool = reviewed(evidence, package.name, NSS_TOOL)
    report = image["locked_json"](package / "verification.json", NSS_REPORT)
    with (package / "recipe-response.json").open("rb") as response:
        raw = response.read(tool["MAX_RECEIPT"] + 1)
    require(len(raw) <= tool["MAX_RECEIPT"] and sha256(raw).hexdigest() == report["download_receipt_sha256"],
            "Changed NSS recipe response")
    spec = report["recipe_descriptor"]
    source = report["source_descriptor"]
    cache["verified_signatures"]({spec["store_path"]: spec, source["store_path"]: source},
                                 evidence / "P0-05-postgres-cached-recipes" / "check-signatures.swift")
    encoded = cache["decode_receipt"](raw)["recipe"]["compressed_base64"]
    nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
    advertised_tool = reviewed(evidence, "P0-05-postgres-advertised-recipe-bytes", tool["RECIPE_TOOL"])
    dependency = reviewed(evidence, "P0-05-postgres-cached-dependencies", advertised_tool["DEPENDENCIES"])
    recipe = cache["extract_recipe"](b64decode(encoded, validate=True), spec, nar["NarReader"])
    details = tool["bind_recipe"](recipe, spec, source, coord, reader, dependency)
    require(details == report["coordinates"],
            "NSS recipe term differs from the independent verification")
    fixed = details["fixed_source"]
    return {spec["store_path"]: recipe}, (source["store_path"], fixed["hash_mode"], fixed["sha256"])


def notice_coverage(evidence):
    component = "P0-05-postgres-candidate-notice-coverage"
    tool = reviewed(evidence, component, NOTICE_TOOL)
    notices = tool["collect"](evidence)
    regenerated = (json.dumps(notices, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")
    require(regenerated == tool["pinned"](evidence / component / "verification.json", NOTICE_REPORT),
            "Candidate notice reports and archives do not reproduce the reviewed index")
    return notices


def state_for(declarations):
    if not declarations:
        return "no_matching_output_observed"
    if len(declarations) == 1:
        return "one_matching_output_observed"
    return "multiple_matching_outputs_observed"


def notice_candidates(notices, source_graph, original, matches, nss_source):
    require(notices["source_graph_sha256"] == EXTENDED_REPORT and type(notices["candidate_owner_count"]) is int
            and notices["candidate_owner_count"] == 41
            and notices["owners"].keys() == source_graph["owners"].keys() and len(notices["owners"]) == 41,
            "Candidate notice inventory differs")
    result = {}
    known_scopes = dict.fromkeys(source_graph["shared_fixed_identity_paths"], "shared_fixed_source")
    known_scopes.update(dict.fromkeys(source_graph["new_usable_candidate_paths"], "new_candidate_source"))
    for identifier, row in notices["owners"].items():
        owner = original[identifier]
        source = source_graph["owners"][identifier]
        path, recipe = owner["store_path"], row["advertised_recipe"]
        declaration = source["output_declaration"]
        require(owner["active_profile"] is True and source["active_profile"] is True
                and owner["deriver"] is source["registered_deriver"] is row["registered_deriver"] is None
                and owner["registered_nar_hash"] == source["registered_nar_hash"]
                and owner["registry_state"] == "no_registered_deriver" and not owner["observed_outputs"]
                and all(owner[field] == source[field] == row[field] for field in ("id", "name", "version", "store_path"))
                and row["id"] == identifier and source["advertised_recipe"] == recipe
                and isinstance(row["notices"], list) and row["notices"] and len(source["candidate_sources"]) == 1,
                "Candidate notice owner differs from the historic owner or source graph")
        declared = source["candidate_sources"][0]
        require(declared["path"] == row["declared_source_path"], "Candidate notice declared source path differs")
        verified = (row["verified_notice_source_path"], row["verified_source_hash_mode"], row["verified_source_sha256"])
        if declared["state"] == "no_supported_fixed_hash":
            require(owner["name"] == "nss-cacert" and row["scope"] == "nss_declared_extraction"
                    and declared["path"] != verified[0] and verified == nss_source, "NSS extraction or notice source differs")
        else:
            require(declared["state"] == "fixed_source_coordinates" and row["scope"] == known_scopes[declared["path"]]
                    and verified == (declared["path"], declared["hash_mode"], declared["sha256"]),
                    "Verified candidate notice source differs from the declared fixed output")
        candidates = [item for item in matches.get(path, []) if item["deriver"] == recipe]
        require(len(candidates) == 1, "Candidate notice recipe requires one matching output")
        candidate = candidates[0]
        require(candidate["evidence"] == "advertised_candidate" and candidate["platform"] == "aarch64-linux"
                and candidate["deriver_sha256"] == source["advertised_recipe_sha256"]
                and (candidate["output"], candidate["declared_output_hash_algorithm"], candidate["declared_output_hash"])
                == (declaration["name"], declaration["hash_algorithm"], declaration["hash"]),
                "Candidate notice recipe does not reproduce its declared output")
        result[identifier] = {"deriver": recipe, "output": declaration["name"], "source_scope": row["scope"]}
    return result


def reconcile_owners(original, matches, inventory, notice_links):
    owners = {}
    for identifier, previous in original.items():
        declarations = matches.get(previous["store_path"], [])
        historical = [item for item in declarations if item["evidence"] in ORIGINAL_GROUPS]
        require(historical == previous["observed_outputs"] and state_for(historical) == previous["state"],
                "Historic recipe declarations changed in the refreshed corpus")
        owners[identifier] = {**previous, "state": state_for(declarations), "previous_state": previous["state"],
                              "observed_outputs": declarations, "registered_recipe_available": previous["deriver"] in inventory,
                              "candidate_notice_link": notice_links.get(identifier)}
    return owners


def summarize(owners):
    return {state: {profile: dict(Counter(row["state"] for row in owners.values()
                                          if row["registry_state"] == state and row["active_profile"] is active))
                    for profile, active in (("active", True), ("inactive", False))}
            for state in ("no_registered_deriver", "registered_deriver_absent")}


def verify(archive, evidence):
    base = reviewed(evidence, "P0-05-postgres-unresolved-owner-index", BASE_TOOL)
    extension = reviewed(evidence, "P0-05-postgres-advertised-resolved-sources", EXTENDED_TOOL)
    coordinate_dir = evidence / "P0-05-postgres-advertised-source-coordinates"
    candidate = extension["coordinate_verifier"](coordinate_dir / "verify.py")
    prior_dir = evidence / "P0-05-postgres-resolved-cache-sources"
    resolved = base["reviewed_reader"](evidence)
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
    combined = owner["checked_union"](registry, original, cached, image_paths)
    prerequisites = resolved["authenticated_dependencies"](evidence, cache, coord, image, reader)
    partial = locked(evidence / "P0-05-postgres-cached-source-coordinates" / "verification.json", candidate["PARTIAL"])
    previous = resolved["extend_direct_closure"](combined, prerequisites, partial["owners"], image_paths, registry)
    advertised, _ = candidate["advertised_recipes"](evidence, cache, transport, coord, reader, image)
    require(not advertised.keys() & (previous.keys() | registry.keys() | image_paths), "Advertised recipe inventory overlaps")
    earlier = locked(coordinate_dir / "verification.json", extension["COORDINATE_REPORT"])
    direct, direct_rows = extension["direct_recipes"](evidence, cache, coord, image, reader, transport)
    inventory = extension["extend_corpus"](previous | advertised, direct, registry, image_paths, earlier, direct_rows)
    nss, nss_source = nss_recipe(evidence, cache, coord, reader, image)
    require(not nss.keys() & (inventory.keys() | registry.keys() | image_paths), "NSS recipe inventory overlaps")
    inventory |= nss
    corpus = (dict.fromkeys(original, "locked_image") | dict.fromkeys(cached, "cached_owner")
              | dict.fromkeys(prerequisites, "cached_direct_dependency") | dict.fromkeys(advertised, "advertised_candidate")
              | dict.fromkeys(direct, "advertised_direct_dependency") | dict.fromkeys(nss, "nss_fixed_source"))
    require(inventory.keys() == corpus.keys() and Counter(corpus.values()) == ORIGINAL_GROUPS | NEW_GROUPS,
            "Recipe output corpus differs")

    baseline = locked(evidence / "P0-05-postgres-unresolved-owner-index" / "verification.json", BASE_REPORT)
    owners = coord["owner_rows"](scanner, index, registry)
    recovered = locked(prior_dir / "verification.json", base["RECOVERED_REPORT"])["owners"]
    unresolved = base["unresolved_owners"](owners, transport["coordinates"](evidence)["owners"], recovered, previous)
    require(baseline["owners"].keys() == unresolved.keys()
            and all(all(type(baseline["owners"][identifier][field]) is type(value)
                        and baseline["owners"][identifier][field] == value for field, value in row.items())
                    for identifier, row in unresolved.items()), "Historic unresolved owner inventory differs")
    targets = {row["store_path"] for row in unresolved.values()}
    matches, unreadable, paths, profiles = base["match_outputs"](
        inventory, targets, corpus, lambda recipe, raw: base["output_term"](recipe, raw, coord, reader))
    require([item for item in unreadable if item["evidence"] in ORIGINAL_GROUPS] == baseline["unreadable_recipes"],
            "Historic unreadable recipe inventory differs")
    sources = locked(evidence / "P0-05-postgres-advertised-resolved-sources" / "verification.json", EXTENDED_REPORT)
    require(sources["recipe_count"] == len(inventory) - len(nss) and sources["image_sha256"] == image["ARCHIVE_HASH"],
            "Advertised source graph inventory differs")
    notices = notice_coverage(evidence)
    links = notice_candidates(notices, sources, baseline["owners"], matches, nss_source)
    refreshed = reconcile_owners(baseline["owners"], matches, inventory, links)
    return {"image_sha256": image["ARCHIVE_HASH"], "previous_report_sha256": BASE_REPORT,
            "advertised_source_report_sha256": EXTENDED_REPORT, "nss_source_recipe_report_sha256": NSS_REPORT,
            "candidate_notice_report_sha256": NOTICE_REPORT, "recipe_count": len(inventory),
            "recipe_groups": dict(Counter(corpus.values())), "parsed_recipe_count": len(inventory) - len(unreadable),
            "profile_output_recipe_count": profiles, "declared_output_count": sum(paths.values()),
            "distinct_declared_output_paths": len(paths), "paths_with_multiple_declarations": sum(count > 1 for count in paths.values()),
            "unreadable_recipes": unreadable, "scoped_owner_count": len(refreshed), "notice_candidate_owner_count": len(links),
            "registered_recipe_available_count": sum(row["registered_recipe_available"] for row in refreshed.values()),
            "observed_states": summarize(refreshed), "owners": refreshed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.image, Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, sqlite3.Error, tarfile.TarError, lzma.LZMAError,
            zlib.error, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
