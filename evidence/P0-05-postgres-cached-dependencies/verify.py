"""Authenticate the exact cached PostgreSQL build dependency recipes."""

import argparse
import ast
from base64 import b64decode, b64encode
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import re
import subprocess
import tempfile


CACHE_TOOL = "2db506876ce91c056b32c8cc5a64fd34fb31dd0041f692a6cb0547498ceb222b"
SURVEY_TOOL = "a9297673329ebd5ec66c53452bbdd16bfe1878b5a27854f4ac88709b62a0c400"
SURVEY_REPORT = "a12d1eb9f6b00760ed2e366bbf41c3560ac0e521e853750ef46d1bed0abbbe0a"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cache_verifier(path):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == CACHE_TOOL, "Changed reviewed recipe verification tool")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(data, str(path), "exec"), scope)
    return scope


def frozen_candidates(evidence, cache, survey, transport):
    prior = evidence / "P0-05-postgres-cached-source-coordinates" / "verification.json"
    coordinates = prior.read_bytes()
    require(sha256(coordinates).hexdigest() == survey["COORDINATES"], "Changed reviewed dependency scope")
    paths = survey["dependency_paths"](cache["decode_receipt"](coordinates), transport["STORE_PATH"])
    retained = evidence / "P0-05-postgres-missing-dependencies" / "observations.json.gz"
    with gzip.open(retained, "rb") as source:
        raw = source.read(cache["MAX_RECEIPT"] + 1)
    require(len(raw) <= cache["MAX_RECEIPT"] and sha256(raw).hexdigest() == SURVEY_REPORT, "Changed reviewed dependency survey")
    report = cache["decode_receipt"](raw)
    rows = report["observations"]
    scope = {(origin, path) for origin in transport["ORIGINS"] for path in paths}
    require(report["recovered_coordinates_sha256"] == survey["COORDINATES"] and report["dependency_count"] == len(paths)
            and len(rows) == len(scope) and {(row["origin"], row["store_path"]) for row in rows} == scope,
            "Dependency survey covers a different set of cache requests")
    candidates = {row["store_path"]: cache["decode_descriptor"](row, transport) for row in rows if row["origin"] == "nixos"}
    require(candidates.keys() == set(paths), "NixOS cached dependencies differ from the reviewed scope")
    return candidates


def acquire(candidates, cache, transport):
    version = transport["curl_version"]()
    with ThreadPoolExecutor(max_workers=4) as workers:
        rows = list(workers.map(lambda spec: cache["fetch"](spec, transport), candidates.values()))
    return {"dependency_survey_sha256": SURVEY_REPORT, "curl_version": version, "observations": rows}


def observed_recipe(recipe, specification, coord, reader):
    outputs, dependencies, _, platform = coord["parse_recipe"](recipe, reader)
    # The reviewed parser validates the term before this read of its input-source field.
    call = ast.parse(recipe.decode("utf-8"), mode="eval").body
    inputs = ast.literal_eval(call.args[2])
    builder = ast.literal_eval(call.args[4])
    store_path = coord["STORE_PATH"]
    if platform == "aarch64-linux":
        root, *components = builder.removeprefix("/nix/store/").split("/")
        require(store_path.fullmatch("/nix/store/" + root) and all(
            re.fullmatch(r"[A-Za-z0-9+._?=-]+", part) and part not in {".", ".."} for part in components),
            "Linux builder path is outside the canonical store object")
    require(outputs and all(re.fullmatch(r"[A-Za-z0-9_+.-]{1,128}", name) and name not in {".", ".."}
                            and store_path.fullmatch(path) and ((algorithm, digest) == ("", "")
                            or algorithm in {"sha256", "r:sha256"} and re.fullmatch(r"[0-9a-f]{64}", digest))
                            for name, (path, algorithm, digest) in outputs.items()), "Unsupported dependency recipe output")
    require(len(inputs) == len(set(inputs)) and sorted(set(dependencies).union(inputs)) == specification["references"],
            "Recipe inputs differ from signed reference set")
    return {"state": "recipe_verified", "recipe_sha256": sha256(recipe).hexdigest(), "recipe_bytes": len(recipe),
            "platform": platform, "output_names": sorted(outputs)}


def verify_results(candidates, receipt, cache, transport, coord, reader, nar_reader):
    require(isinstance(receipt, dict), "Dependency download receipt is not an object")
    version = receipt.get("curl_version")
    version = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
    require(receipt.get("dependency_survey_sha256") == SURVEY_REPORT and version is not None
            and tuple(map(int, version.groups())) >= (8, 4, 0), "Unexpected dependency download scope")
    entries = receipt.get("observations")
    require(isinstance(entries, list) and all(isinstance(row, dict) and isinstance(row.get("store_path"), str) for row in entries),
            "Malformed dependency download inventory")
    downloads = {row["store_path"]: row for row in entries}
    require(downloads.keys() == candidates.keys() and len(downloads) == len(entries), "Dependency download inventory differs")
    result = {}
    for path, spec in sorted(candidates.items()):
        observation = downloads[path]
        row = {key: spec[key] for key in ("url", "references", "nar_sha256", "nar_size", "file_sha256", "file_size",
                                          "text_address", "descriptor_body_sha256")}
        row.update({"signer": cache["CACHE_KEY_ID"], "signed_fingerprint_sha256": sha256(spec["fingerprint"].encode("ascii")).hexdigest(),
                    "http_status": observation.get("http_status"), "curl_exit": observation.get("curl_exit")})
        result[path] = row
        if not cache["complete_download"](observation, spec, transport):
            row["state"] = "download_unconfirmed"
            continue
        try:
            encoded = observation["compressed_base64"]
            require(isinstance(encoded, str) and len(encoded) == 4 * ((spec["file_size"] + 2) // 3),
                    "Dependency receipt body length differs")
            compressed = b64decode(encoded, validate=True)
            require(b64encode(compressed).decode("ascii") == encoded, "Dependency receipt body encoding differs")
            recipe = cache["extract_recipe"](compressed, spec, nar_reader)
            row.update(observed_recipe(recipe, spec, coord, reader))
        except (ValueError, SyntaxError, TypeError, RecursionError, lzma.LZMAError):
            row["state"] = "recipe_verification_failed"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", type=Path, help="download observed objects and retain a new receipt")
    mode.add_argument("--responses", type=Path, help="replay an existing plain or gzip receipt")
    args = parser.parse_args()
    evidence = Path(__file__).resolve().parents[1]
    try:
        prior = evidence / "P0-05-postgres-cached-recipes"
        cache = cache_verifier(prior / "verify.py")
        survey = cache["load_reviewed"](evidence / "P0-05-postgres-missing-dependencies" / "discover.py", SURVEY_TOOL)
        transport = survey["reviewed_transport"](evidence)
        coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
        reader = coord["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
        nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
        candidates = frozen_candidates(evidence, cache, survey, transport)
        cache["verified_signatures"](candidates, prior / "check-signatures.swift")
        if args.download is not None:
            require(not os.path.lexists(args.download), "Dependency receipt already exists")
            with tempfile.NamedTemporaryFile(dir=args.download.parent) as pending:
                receipt = acquire(candidates, cache, transport)
                raw = (json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
                pending.write(raw)
                pending.flush()
                os.fsync(pending.fileno())
                os.link(pending.name, args.download)
        else:
            opener = gzip.open if args.responses.suffix == ".gz" else open
            with opener(args.responses, "rb") as source:
                raw = source.read(2 * cache["MAX_RECEIPT"] + 1)
            require(len(raw) <= 2 * cache["MAX_RECEIPT"], "Dependency download receipt exceeds its bound")
            receipt = cache["decode_receipt"](raw)
        rows = verify_results(candidates, receipt, cache, transport, coord, reader, nar["NarReader"])
        states = Counter(row["state"] for row in rows.values())
        report = {"dependency_survey_sha256": SURVEY_REPORT, "download_observations_sha256": sha256(raw).hexdigest(),
                  "verified_signature_count": len(candidates), "state_counts": dict(states), "recipes": rows}
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
        if states["recipe_verified"] != len(candidates):
            parser.exit(2, "Some cached dependencies remain unverified\n")
    except (OSError, EOFError, ValueError, KeyError, RecursionError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
