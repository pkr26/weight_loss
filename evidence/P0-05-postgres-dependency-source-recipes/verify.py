"""Authenticate four exact PostgreSQL source recipes and their published outputs."""

import argparse
from base64 import b64decode, b64encode
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import tarfile
import tempfile
import zlib


SURVEY_TOOL = "94b2e19d6d22106f02ec7c6d9d1ce165e6cecc1ef00c7cca18c3c65f1db7f307"
SURVEY = "a007460db3a00b4d4ef668c05f114c564935b135cf57135167ca68d58885546d"
RECIPE_TOOL = "073558dd89715da3b1e4f42800927ac3bfefd2a89e8f58be3e1e3d55babc1f7d"
MAX_RECEIPT = 128 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed(path, digest):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == digest, "Changed reviewed PostgreSQL source evidence tool")
    namespace = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), namespace)
    return namespace


def source_descriptor(row, survey, cache, transport):
    fields = row["published_descriptor"]
    response = row["response"]
    path = response["store_path"]
    address = fields["content_address"]
    require(isinstance(address, str) and address.startswith(("fixed:sha256:", "fixed:r:sha256:")),
            "Fixed source content address kind differs")
    recursive = address.startswith("fixed:r:sha256:")
    prefix = "fixed:r:" if recursive else "fixed:"
    digest = cache["hash_from_nix32"](address.removeprefix(prefix)).hex()
    nar_hash = fields["nar_hash_nix32"]
    require(row["role"] == "declared_source_path" and response["origin"] == "nixos"
            and type(response["http_status"]) is int and response["http_status"] == 200
            and type(response["curl_exit"]) is int and response["curl_exit"] == 0
            and fields["store_path"] == path and fields["references"] == [] and type(fields["references_field_present"]) is bool
            and row["state"] == ("descriptor_present" if recursive else "flat_descriptor_unverified")
            and (not recursive or address == "fixed:r:" + nar_hash) and survey["fixed_path"](path, address, cache) == path
            and type(fields["nar_size"]) is int and 0 < fields["nar_size"] < 2**64 and len(fields["signatures"]) == 1
            and transport["supported_signature"](fields["signatures"][0]), "Published fixed source identity differs")
    signer, signature = fields["signatures"][0].split(":", 1)
    require(signer == cache["CACHE_KEY_ID"], "Published fixed source signer differs")
    return {"store_path": path, "hash_mode": "recursive" if recursive else "flat", "output_sha256": digest,
            "nar_sha256": cache["hash_from_nix32"](nar_hash).hex(), "nar_size": fields["nar_size"],
            "signature": signature, "fingerprint": ";".join(("1", path, nar_hash, str(fields["nar_size"]), "")),
            "references_field_present": fields["references_field_present"], "published_deriver_hint": fields["advertised_deriver"],
            "descriptor_body_sha256": response["body_sha256"]}


def specifications(packet, survey, cache, transport):
    owners = packet["owners"]
    paths = {row[key]: key for row in owners.values() for key in ("source_input_recipe", "declared_source_path")}
    controls = [(origin, path) for origin, (_, path) in transport["ORIGINS"].items()]
    positive = packet["positive_controls"]
    require(len(owners) == 4 and len(paths) == 8 and packet["positive_controls_passed"] is True
            and all(identifier == row["id"] for identifier, row in owners.items())
            and len(positive) == len(controls) == 2 and len(packet["observations"]) == 16
            and all(item["role"] == "positive_control" and item["state"] == "descriptor_present"
                    and (item["response"]["origin"], item["response"]["store_path"]) == request
                    for request, item in zip(controls, positive)), "Dependency source survey scope differs")
    checks = set()
    recipes, outputs = {}, {}
    for row in packet["observations"]:
        raw = row["response"]
        origin, path = raw["origin"], raw["store_path"]
        require(origin in transport["ORIGINS"] and path in paths and row["role"] == paths[path] and (origin, path) not in checks,
                "Dependency source response request identity differs")
        checks.add((origin, path))
        if origin == "supabase":
            require(row["state"] == "not_found" and raw["http_status"] == 404, "Expected source cache miss differs")
        elif row["role"] == "source_input_recipe":
            specification = cache["decode_descriptor"](raw, transport)
            require(row["state"] == "text_descriptor_unverified" and specification == row["published_descriptor"],
                    "Selected source recipe descriptor differs")
            recipes[path] = specification
        else:
            outputs[path] = source_descriptor(row, survey, cache, transport)
    require(len(recipes) == len(outputs) == len(owners) and len(checks) == 2 * len(paths)
            and Counter(row["hash_mode"] for row in outputs.values()) == {"flat": 1, "recursive": 3},
            "Published recipe and fixed output inventory differs")
    return recipes, outputs


def receipt(args, recipes, cache, transport):
    if args.download is None:
        with args.responses.open("rb") as source:
            raw = source.read(MAX_RECEIPT + 1)
        require(len(raw) <= MAX_RECEIPT, "Source recipe response container exceeds its bound")
        return raw
    require(not os.path.lexists(args.download), "Source recipe download receipt already exists")
    version = transport["curl_version"]()
    with ThreadPoolExecutor(max_workers=4) as workers:
        rows = list(workers.map(lambda spec: cache["fetch"](spec, transport), recipes.values()))
    result = {"survey_sha256": SURVEY, "curl_version": version, "observations": rows}
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")
    require(len(raw) <= MAX_RECEIPT, "Source recipe response container exceeds its bound")
    with tempfile.NamedTemporaryFile(dir=args.download.parent) as pending:
        pending.write(raw)
        pending.flush()
        os.fsync(pending.fileno())
        os.link(pending.name, args.download)
    return raw


def bind_source(text, recipe, source, owner, coord, reader, dependency):
    metadata = dependency["observed_recipe"](text, recipe, coord, reader)
    outputs, _, env, _ = coord["parse_recipe"](text, reader)
    mode = source["hash_mode"]
    algorithm = {"flat": "sha256", "recursive": "r:sha256"}[mode]
    require(owner["input_reference_state"] == "declared_input_output_unverified"
            and owner["source_input_label"] == "out" and owner["source_input_recipe"] == recipe["store_path"]
            and owner["declared_source_path"] == source["store_path"]
            and (mode != "recursive" or source["output_sha256"] == source["nar_sha256"])
            and outputs == {"out": [source["store_path"], algorithm, source["output_sha256"]]},
            "Verified recipe does not produce the declared fixed source output")
    coordinates = coord["fixed_source"](outputs["out"], env)
    require(coordinates["state"] in {"fixed_source_coordinates", "fixed_hash_without_safe_origin"}
            and coordinates["hash_mode"] == mode and coordinates["sha256"] == source["output_sha256"],
            "Recipe fixed output metadata contradicts its authenticated declaration")
    return {**metadata, "input_reference_state": "fixed_source_output_verified",
            "fixed_output": {"path": source["store_path"], "hash_mode": mode, "sha256": source["output_sha256"]},
            "declared_coordinates": coordinates}


def verify_downloads(raw, owners, recipes, sources, cache, transport, recipe_tool, response, coord, reader, nar, dependency):
    packet = cache["decode_receipt"](raw)
    require(isinstance(packet, dict) and packet.keys() == {"survey_sha256", "curl_version", "observations"}
            and packet["survey_sha256"] == SURVEY, "Source recipe response scope differs")
    version = packet["curl_version"]
    version = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
    items = packet["observations"]
    require(version is not None and tuple(map(int, version.groups())) >= (8, 4, 0) and isinstance(items, list)
            and all(isinstance(row, dict) and isinstance(row.get("store_path"), str) for row in items),
            "Source recipe response version or inventory differs")
    downloads = {row["store_path"]: row for row in items}
    owner_recipes = {row["source_input_recipe"]: row for row in owners.values()}
    require(downloads.keys() == recipes.keys() == owner_recipes.keys() and len(downloads) == len(items) == len(owners)
            and all(identifier == row["id"] for identifier, row in owners.items())
            and sources.keys() == {row["declared_source_path"] for row in owners.values()} and len(sources) == len(owners),
            "Source recipe response coverage differs")
    results = {}
    for path, owner in sorted(owner_recipes.items()):
        recipe, row = recipes[path], downloads[path]
        source = sources[owner["declared_source_path"]]
        recipe_tool["validate_download"](row, recipe, response["valid_http_metadata"])
        information = {**owner, "previous_input_reference_state": owner["input_reference_state"],
                       "http_status": row["http_status"], "curl_exit": row["curl_exit"],
                       "recipe_descriptor": recipe, "source_descriptor": source, "verified_signer": cache["CACHE_KEY_ID"],
                       "state": "download_unconfirmed"}
        results[owner["id"]] = information
        if not cache["complete_download"](row, recipe, transport):
            continue
        try:
            encoded = row["compressed_base64"]
            require(isinstance(encoded, str) and len(encoded) == 4 * ((recipe["file_size"] + 2) // 3),
                    "Source recipe response encoding length differs")
            compressed = b64decode(encoded, validate=True)
            require(b64encode(compressed).decode("ascii") == encoded, "Source recipe response encoding differs")
            text = cache["extract_recipe"](compressed, recipe, nar["NarReader"])
            information.update(bind_source(text, recipe, source, owner, coord, reader, dependency))
        except (ValueError, TypeError, KeyError, SyntaxError, RecursionError, lzma.LZMAError) as error:
            information.update({"state": "recipe_verification_failed", "verification_error": str(error)})
    return results


def verify(args, evidence):
    recipe_tool = reviewed(evidence / "P0-05-postgres-advertised-recipe-bytes" / "verify.py", RECIPE_TOOL)
    survey_dir = evidence / "P0-05-postgres-dependency-owner-sources"
    survey = reviewed(survey_dir / "discover.py", SURVEY_TOOL)
    cache_dir = evidence / "P0-05-postgres-cached-recipes"
    cache = recipe_tool["cache_verifier"](cache_dir / "verify.py")
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    response = cache["load_reviewed"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py", survey["RESPONSE_TOOL"])
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
    dependency = cache["load_reviewed"](evidence / "P0-05-postgres-cached-dependencies" / "verify.py", recipe_tool["DEPENDENCIES"])
    survey_file = survey_dir / "observations.json"
    survey_raw = response["pinned_file"](survey_file, SURVEY)
    lookup = survey["collect"](args.image, evidence, survey_file)
    canonical = (json.dumps(lookup, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")
    require(canonical == survey_raw, "Replayed source survey differs from reviewed bytes")
    recipes, sources = specifications(lookup, survey, cache, transport)
    cache["verified_signatures"](recipes | sources, cache_dir / "check-signatures.swift")
    raw = receipt(args, recipes, cache, transport)
    rows = verify_downloads(raw, lookup["owners"], recipes, sources, cache, transport, recipe_tool, response, coord, reader, nar, dependency)
    return {"survey_sha256": SURVEY, "image_sha256": lookup["image_sha256"], "response_sha256": sha256(raw).hexdigest(),
            "verified_recipe_descriptor_signatures": len(recipes), "verified_source_descriptor_signatures": len(sources),
            "state_counts": dict(Counter(row["state"] for row in rows.values())), "owners": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", type=Path, help="download exact recipe objects and store a new receipt")
    mode.add_argument("--responses", type=Path, help="replay the saved download receipt")
    args = parser.parse_args()
    try:
        report = verify(args, Path(__file__).resolve().parents[1])
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, RecursionError, sqlite3.Error, tarfile.TarError,
            lzma.LZMAError, zlib.error, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    if report["state_counts"].get("recipe_verified") != 4:
        parser.exit(2, "Some source recipes remain unverified\n")


if __name__ == "__main__":
    main()
