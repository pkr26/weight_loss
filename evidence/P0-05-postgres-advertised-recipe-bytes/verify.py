"""Authenticate the available PostgreSQL advertised recipe objects and their output terms."""

import argparse
from base64 import b64decode, b64encode
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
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


CACHE = "2db506876ce91c056b32c8cc5a64fd34fb31dd0041f692a6cb0547498ceb222b"
DEPENDENCIES = "bd3486f25e9e8dfb87bd38f162dbaba09bc12867351521082209c1059e60d958"
LOOKUP = "f9822dcd3e750cbfddf6fd886b48d184d0d921028f3286c2bd2322cd568863f8"
LOOKUP_GZIP = "33951a42c7654351de5d974e62ff91951c29ec3f54caaaa2ad80f0bacdf81e9a"
LOOKUP_GZIP_BYTES = 56900
LOOKUP_REPORT = "71284ca575753ae80252c46b5525958b678ab0b0a03e3eee099af392dd530b53"
LOOKUP_REPORT_BYTES = 214510
DOWNLOAD_KEYS = {"store_path", "url", "observed_at_utc", "curl_exit", "http_status", "transfer_bytes", "headers"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cache_verifier(path):
    source = path.read_bytes()
    require(sha256(source).hexdigest() == CACHE, "Changed reviewed recipe verifier")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), module)
    return module


def lookup_receipt(path, decode):
    with path.open("rb") as source:
        compressed = source.read(LOOKUP_GZIP_BYTES + 1)
    require(len(compressed) == LOOKUP_GZIP_BYTES and sha256(compressed).hexdigest() == LOOKUP_GZIP,
            "Reviewed recipe descriptor container differs")
    with gzip.GzipFile(fileobj=BytesIO(compressed), mode="rb") as source:
        raw = source.read(LOOKUP_REPORT_BYTES + 1)
    require(len(raw) == LOOKUP_REPORT_BYTES and sha256(raw).hexdigest() == LOOKUP_REPORT,
            "Reviewed recipe descriptor receipt differs")
    return decode(raw)


def candidates(evidence, lookup, report, cache, transport, response_reader):
    scope_path = evidence / "P0-05-postgres-output-cache-signatures" / "verification.json"
    contents = scope_path.read_bytes()
    require(sha256(contents).hexdigest() == lookup["SIGNED_OUTPUTS"], "Changed signed output fingerprint report")
    scope = lookup["targets"](cache["decode_receipt"](contents), transport)
    observations = report["observations"]
    destinations = transport["ORIGINS"]
    controls = [(origin, path) for origin, (_, path) in destinations.items()]
    expected_requests = {(origin, path) for origin in destinations for path in scope}
    positive = report["positive_controls"]
    require(report["output_fingerprint_report_sha256"] == lookup["SIGNED_OUTPUTS"] and report["recipe_count"] == len(scope)
            and report["outputs_by_advertised_recipe"] == scope and len(observations) == len(expected_requests)
            and {(row["origin"], row["store_path"]) for row in observations} == expected_requests
            and [(row["origin"], row["store_path"]) for row in positive] == controls,
            "Recipe descriptor scope differs")
    for request, row in zip(controls, positive):
        validated = response_reader["observe_descriptor"](row, request, None, cache, transport)
        require(validated["state"] == "descriptor_present", "Recipe descriptor positive control did not pass")
    available = {}
    for row in observations:
        request = (row["origin"], row["store_path"])
        response_reader["observe_descriptor"](row, request, None, cache, transport)
        if row["state"] != "descriptor_present":
            require(row["state"] == "not_found", "Unresolved recipe descriptor lookup outcome")
            continue
        require(row["origin"] == "nixos" and row["store_path"] not in available, "Unexpected published recipe descriptor")
        path = row["store_path"]
        available[path] = {**cache["decode_descriptor"](row, transport), "advertised_outputs": scope[path]}
    remaining = sorted(scope.keys() - available.keys())
    require(len(available) == 40 and len(remaining) == 21
            and sum(len(item["advertised_outputs"]) for item in available.values()) == 41,
            "Available recipe descriptor inventory differs")
    return available, remaining


def acquire(specifications, cache, transport):
    version = transport["curl_version"]()
    with ThreadPoolExecutor(max_workers=4) as workers:
        rows = list(workers.map(lambda item: cache["fetch"](item, transport), specifications.values()))
    return {"recipe_lookup_sha256": LOOKUP_REPORT, "curl_version": version, "observations": rows}


def compare_outputs(specification, outputs):
    report = {}
    for path, origins in specification["advertised_outputs"].items():
        matches = [{"name": name, "hash_algorithm": algorithm, "hash": digest}
                   for name, (declared_path, algorithm, digest) in sorted(outputs.items()) if path == declared_path]
        report[path] = {"reported_by": origins, "matching_declarations": matches,
                        "state": "single_declaration" if len(matches) == 1 else ("multiple_declarations" if matches else "no_declaration")}
    return report


def validate_download(row, specification, valid_http):
    require(DOWNLOAD_KEYS <= row.keys() and row["store_path"] == specification["store_path"] and row["url"] == specification["url"],
            "Recipe download response request differs")
    timestamp = row["observed_at_utc"]
    require(isinstance(timestamp, str), "Recipe download timestamp is missing")
    observed = datetime.fromisoformat(timestamp)
    require(observed.tzinfo == timezone.utc and observed.isoformat() == timestamp, "Recipe download timestamp differs")
    code, status, size, headers = (row[key] for key in ("curl_exit", "http_status", "transfer_bytes", "headers"))
    require(valid_http(status, size, headers), "Invalid recipe download HTTP metadata")
    expected = set(DOWNLOAD_KEYS)
    if code is None:
        require(row.get("transport_error") in {"process_timeout", "launch_failed"}
                and status is None and size is None and headers is None, "Invalid recipe download process failure record")
        expected.add("transport_error")
    else:
        require(type(code) is int, "Invalid recipe download process exit code")
        if "compressed_base64" in row:
            require(code == 0 and status == 200 and size == specification["file_size"],
                    "Recipe download body conflicts with its transport record")
            expected.add("compressed_base64")
    require(row.keys() == expected, "Recipe download response fields differ")


def verify_results(specs, receipt, cache, transport, coord, reader, nar, dependency, valid_http):
    require(isinstance(receipt, dict), "Recipe download receipt is not an object")
    version = receipt.get("curl_version")
    version = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
    entries = receipt["observations"]
    require(receipt["recipe_lookup_sha256"] == LOOKUP_REPORT and version is not None and tuple(map(int, version.groups())) >= (8, 4, 0)
            and isinstance(entries, list) and all(isinstance(row, dict) and isinstance(row.get("store_path"), str) for row in entries),
            "Recipe download scope or transport version differs")
    by_path = {row["store_path"]: row for row in entries}
    require(by_path.keys() == specs.keys() and len(by_path) == len(entries), "Recipe download inventory differs")
    results = {}
    for path, specification in sorted(specs.items()):
        receipt_row = by_path[path]
        validate_download(receipt_row, specification, valid_http)
        outcome = {key: specification[key] for key in ("url", "references", "nar_sha256", "nar_size", "file_sha256", "file_size",
                                                        "text_address", "descriptor_body_sha256", "advertised_outputs")}
        outcome.update({"signer": cache["CACHE_KEY_ID"], "http_status": receipt_row.get("http_status"),
                        "curl_exit": receipt_row.get("curl_exit"),
                        "signed_fingerprint_sha256": sha256(specification["fingerprint"].encode("ascii")).hexdigest()})
        results[path] = outcome
        if not cache["complete_download"](receipt_row, specification, transport):
            outcome["state"] = "download_unconfirmed"
            continue
        try:
            encoded = receipt_row["compressed_base64"]
            require(isinstance(encoded, str) and len(encoded) == 4 * ((specification["file_size"] + 2) // 3),
                    "Recipe response encoding length differs")
            compressed = b64decode(encoded, validate=True)
            require(b64encode(compressed).decode("ascii") == encoded, "Recipe response encoding differs")
            recipe = cache["extract_recipe"](compressed, specification, nar["NarReader"])
            metadata = dependency["observed_recipe"](recipe, specification, coord, reader)
            outputs, _, _, _ = coord["parse_recipe"](recipe, reader)
            outcome.update(metadata)
            outcome["output_associations"] = compare_outputs(specification, outputs)
        except (ValueError, SyntaxError, TypeError, RecursionError, lzma.LZMAError):
            outcome["state"] = "recipe_verification_failed"
    return results


def download_receipt(args, specifications, cache, transport):
    limit = 2 * cache["MAX_RECEIPT"]
    if args.download is None:
        with args.responses.open("rb") as source:
            raw = source.read(limit + 1)
        require(len(raw) <= limit, "Recipe download receipt container exceeds its bound")
        if raw.startswith(b"\x1f\x8b"):
            with gzip.GzipFile(fileobj=BytesIO(raw), mode="rb") as source:
                raw = source.read(limit + 1)
        require(len(raw) <= limit, "Recipe download receipt exceeds its bound")
        return raw
    require(not os.path.lexists(args.download), "Recipe download receipt already exists")
    report = acquire(specifications, cache, transport)
    raw = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    require(len(raw) <= limit, "Recipe download receipt exceeds its bound")
    with tempfile.NamedTemporaryFile(dir=args.download.parent) as pending:
        pending.write(raw)
        pending.flush()
        os.fsync(pending.fileno())
        os.link(pending.name, args.download)
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", type=Path, help="Acquire the known recipe objects and retain a new response receipt")
    mode.add_argument("--responses", type=Path, help="Replay an existing plain or gzip response receipt")
    args = parser.parse_args()
    evidence = Path(__file__).resolve().parents[1]
    try:
        prior = evidence / "P0-05-postgres-cached-recipes"
        cache = cache_verifier(prior / "verify.py")
        lookup_dir = evidence / "P0-05-postgres-advertised-recipe-cache"
        lookup = cache["load_reviewed"](lookup_dir / "discover.py", LOOKUP)
        response_reader = lookup["reviewed_reader"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py")
        transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
        coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
        reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
        nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
        dependency = cache["load_reviewed"](evidence / "P0-05-postgres-cached-dependencies" / "verify.py", DEPENDENCIES)
        scope = lookup_receipt(lookup_dir / "observations.json.gz", cache["decode_receipt"])
        specifications, missing = candidates(evidence, lookup, scope, cache, transport, response_reader)
        cache["verified_signatures"](specifications, prior / "check-signatures.swift")
        raw = download_receipt(args, specifications, cache, transport)
        outcomes = verify_results(specifications, cache["decode_receipt"](raw), cache, transport, coord, reader, nar,
                                  dependency, response_reader["valid_http_metadata"])
        states = Counter(item["state"] for item in outcomes.values())
        associations = Counter(row["state"] for item in outcomes.values() for row in item.get("output_associations", {}).values())
        print(json.dumps({"recipe_lookup_sha256": LOOKUP_REPORT, "download_receipt_sha256": sha256(raw).hexdigest(),
                          "verified_signature_count": len(specifications), "state_counts": dict(states),
                          "output_association_counts": dict(associations), "earlier_recipe_misses": missing, "recipes": outcomes},
                         indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, RecursionError, subprocess.TimeoutExpired, zlib.error) as error:
        parser.exit(1, f"{error}\n")
    if states["recipe_verified"] != len(specifications):
        parser.exit(2, "Some recipe objects remain unverified\n")


if __name__ == "__main__":
    main()
