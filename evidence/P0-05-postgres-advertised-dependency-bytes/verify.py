"""Authenticate exact cached direct dependencies of the advertised PostgreSQL recipes."""

import argparse
from base64 import b64decode, b64encode
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
from io import BytesIO
import json
import lzma
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zlib


RECIPE_TOOL = "073558dd89715da3b1e4f42800927ac3bfefd2a89e8f58be3e1e3d55babc1f7d"
SURVEY_TOOL = "7a0c66170126b40868147faa226da80e9cef6cfc91350fbf69ccffb7eb77e5a8"
LOOKUP = "957a5fb4753dc38fbd92cea08ba7b94dfc8c7c6dfb45e14c7f6de3909cf438dd"
LOOKUP_BYTES = 550055
LOOKUP_GZIP = "8d99bd6436a2aa923dd47e1c356af541d4f3b037fafca3a10369b579eab145d9"
LOOKUP_GZIP_BYTES = 139419


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned_module(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == RECIPE_TOOL, "Reviewed recipe verifier changed")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def read_lookup(path, decode):
    with path.open("rb") as source:
        compressed = source.read(LOOKUP_GZIP_BYTES + 1)
    require(len(compressed) == LOOKUP_GZIP_BYTES and sha256(compressed).hexdigest() == LOOKUP_GZIP,
            "Reviewed dependency lookup container differs")
    with gzip.GzipFile(fileobj=BytesIO(compressed), mode="rb") as source:
        raw = source.read(LOOKUP_BYTES + 1)
    require(len(raw) == LOOKUP_BYTES and sha256(raw).hexdigest() == LOOKUP, "Reviewed dependency lookup bytes differ")
    return decode(raw)


def candidates(evidence, survey, report, cache, transport, response):
    coordinates = evidence / "P0-05-postgres-advertised-source-coordinates" / "verification.json"
    owners = survey["targets"](cache["decode_receipt"](response["pinned_file"](coordinates, survey["COORDINATES"])),
                               transport["STORE_PATH"])
    origins = transport["ORIGINS"]
    controls = [(origin, path) for origin, (_, path) in origins.items()]
    expected = controls + [(origin, path) for origin in origins for path in owners]
    positive = report["positive_controls"]
    observations = report["observations"]
    require(report["source_coordinate_report_sha256"] == survey["COORDINATES"] and report["dependency_count"] == len(owners)
            and report["candidate_owners_by_dependency"] == owners and len(positive) == len(controls) == 2
            and len(observations) == 2 * len(owners) and len(expected) == 254, "Dependency lookup schedule differs")
    available = {}
    for index, (request, row) in enumerate(zip(expected, positive + observations)):
        validated = response["observe_descriptor"](row, request, None, cache, transport)
        origin, path = request
        if index < len(controls):
            require(validated["state"] == "descriptor_present", "Dependency lookup positive control failed")
        elif origin == "nixos":
            available[path] = {**cache["decode_descriptor"](row, transport), "candidate_owners": owners[path]}
        else:
            require(validated["state"] == "not_found", "Unexpected Supabase dependency lookup outcome")
    require(available.keys() == owners.keys() and sum(len(row["candidate_owners"]) for row in available.values()) == 243,
            "Available dependency recipe observations differ")
    return available


def responses(args, specifications, cache, transport, recipe):
    if args.download is None:
        return recipe["download_receipt"](args, specifications, cache, transport)
    require(not os.path.lexists(args.download), "Dependency download receipt already exists")
    version = transport["curl_version"]()
    with ThreadPoolExecutor(max_workers=4) as workers:
        items = list(workers.map(lambda spec: cache["fetch"](spec, transport), specifications.values()))
    report = {"dependency_lookup_sha256": LOOKUP, "curl_version": version, "observations": items}
    raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
    require(len(raw) <= 2 * cache["MAX_RECEIPT"], "Dependency download receipt exceeds its bound")
    with tempfile.NamedTemporaryFile(dir=args.download.parent) as pending:
        pending.write(raw)
        pending.flush()
        os.fsync(pending.fileno())
        os.link(pending.name, args.download)
    return raw


def verify_results(specifications, receipt, cache, transport, recipe, response, coord, reader, nar, dependency):
    require(isinstance(receipt, dict) and receipt.keys() == {"dependency_lookup_sha256", "curl_version", "observations"},
            "Dependency download receipt has unexpected fields")
    version = receipt["curl_version"]
    parsed = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
    items = receipt["observations"]
    require(receipt["dependency_lookup_sha256"] == LOOKUP and parsed is not None and tuple(map(int, parsed.groups())) >= (8, 4, 0)
            and isinstance(items, list) and all(isinstance(row, dict) and isinstance(row.get("store_path"), str) for row in items),
            "Dependency download scope or transport version differs")
    by_path = {row["store_path"]: row for row in items}
    require(by_path.keys() == specifications.keys() and len(by_path) == len(items), "Dependency download inventory differs")
    outcomes = {}
    for path, spec in sorted(specifications.items()):
        record = by_path[path]
        recipe["validate_download"](record, spec, response["valid_http_metadata"])
        result = {key: spec[key] for key in ("url", "references", "nar_sha256", "nar_size", "file_sha256", "file_size",
                                             "text_address", "descriptor_body_sha256", "candidate_owners")}
        result.update({"signer": cache["CACHE_KEY_ID"], "http_status": record["http_status"], "curl_exit": record["curl_exit"],
                       "signed_fingerprint_sha256": sha256(spec["fingerprint"].encode("ascii")).hexdigest()})
        outcomes[path] = result
        if not cache["complete_download"](record, spec, transport):
            result["state"] = "download_unconfirmed"
            continue
        try:
            encoded = record["compressed_base64"]
            require(isinstance(encoded, str) and len(encoded) == 4 * ((spec["file_size"] + 2) // 3),
                    "Dependency response encoding length differs")
            body = b64decode(encoded, validate=True)
            require(b64encode(body).decode("ascii") == encoded, "Dependency response encoding differs")
            text = cache["extract_recipe"](body, spec, nar["NarReader"])
            result.update(dependency["observed_recipe"](text, spec, coord, reader))
        except (ValueError, TypeError, SyntaxError, RecursionError, lzma.LZMAError):
            result["state"] = "recipe_verification_failed"
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", type=Path, help="Download the recipes and retain a new receipt")
    mode.add_argument("--responses", type=Path, help="Replay the plain or gzip download receipt")
    args = parser.parse_args()
    evidence = Path(__file__).resolve().parents[1]
    try:
        recipe = pinned_module(evidence / "P0-05-postgres-advertised-recipe-bytes" / "verify.py")
        cache_dir = evidence / "P0-05-postgres-cached-recipes"
        cache = recipe["cache_verifier"](cache_dir / "verify.py")
        lookup_dir = evidence / "P0-05-postgres-advertised-dependency-cache"
        survey = cache["load_reviewed"](lookup_dir / "discover.py", SURVEY_TOOL)
        response = survey["response_reader"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py")
        transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
        coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
        reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
        nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
        dependency = cache["load_reviewed"](evidence / "P0-05-postgres-cached-dependencies" / "verify.py", recipe["DEPENDENCIES"])
        lookup = read_lookup(lookup_dir / "observations.json.gz", cache["decode_receipt"])
        specimens = candidates(evidence, survey, lookup, cache, transport, response)
        cache["verified_signatures"](specimens, cache_dir / "check-signatures.swift")
        raw = responses(args, specimens, cache, transport, recipe)
        results = verify_results(specimens, cache["decode_receipt"](raw), cache, transport, recipe, response, coord, reader, nar, dependency)
        counts = Counter(row["state"] for row in results.values())
        print(json.dumps({"dependency_lookup_sha256": LOOKUP, "download_receipt_sha256": sha256(raw).hexdigest(),
                          "verified_signature_count": len(specimens), "previous_supabase_metadata_misses": len(specimens),
                          "state_counts": dict(counts), "recipes": results}, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, RecursionError, subprocess.TimeoutExpired, zlib.error) as error:
        parser.exit(1, f"{error}\n")
    if counts["recipe_verified"] != len(specimens):
        parser.exit(2, "Some direct dependency recipe objects remain unverified\n")


if __name__ == "__main__":
    main()
