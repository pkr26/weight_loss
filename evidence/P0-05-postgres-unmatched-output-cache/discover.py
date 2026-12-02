"""Observe cache descriptors for exact unmatched PostgreSQL image outputs."""

import argparse
from base64 import b64decode
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess


OWNER_INDEX = "32c5fde8fc09ada333cf0ec9c60f29859989f4128133a8c5f5bfd5d16063e58e"
STORE_INDEX = "b48023d27d91b28f8995720940acdb138f71c7f2dee517b76d3d12733f37d9db"
TRANSPORT = "af8a449c4ad586b3b9148894c97ec9e3df0a7aae8aead56aaca7e14f89e2a271"
CACHE_READER = "2db506876ce91c056b32c8cc5a64fd34fb31dd0041f692a6cb0547498ceb222b"
ARCHIVE_SUFFIX = {"xz": "xz", "zstd": "zst"}
REQUEST_KEYS = {"origin", "store_path", "url", "observed_at_utc", "curl_exit", "http_status", "curl_transfer_bytes", "headers"}
BODY_KEYS = {"body_base64", "body_sha256", "body_bytes"}
HEADER_KEYS = {"content_type", "content_encoding", "content_length", "transfer_encoding", "content_range"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned_file(path, digest):
    contents = path.read_bytes()
    require(sha256(contents).hexdigest() == digest, "Changed reviewed cache survey input")
    return contents


def reviewed_cache(path):
    code = pinned_file(path, CACHE_READER)
    namespace = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(code, str(path), "exec"), namespace)
    return namespace


def output_targets(report, registry, path_pattern):
    owners = report["owners"]
    require(report["unresolved_owner_count"] == len(owners) == 178 and len(registry) == 830, "Owner or registry scope differs")
    targets, hashes = {}, set()
    for identifier, owner in sorted(owners.items()):
        if owner["state"] != "no_matching_output_observed":
            continue
        path = owner["store_path"]
        registered = registry[path]
        scanner = registered["scanner_row"]
        key = path_pattern.fullmatch(path)
        require(key is not None and key[1] not in hashes and path not in targets and owner["id"] == identifier
                and owner["observed_outputs"] == [] and owner["registry_state"] == "no_registered_deriver"
                and owner["deriver"] is None and registered["deriver"] is None
                and type(owner["active_profile"]) is bool and registered["active_profile"] is owner["active_profile"]
                and (scanner["id"], scanner["name"], scanner["version"]) == (identifier, owner["name"], owner["version"])
                and registered["nar_hash"] == owner["registered_nar_hash"]
                and re.fullmatch(r"sha256:[0-9a-f]{64}", registered["nar_hash"])
                and type(registered["nar_size"]) is int and registered["nar_size"] > 0,
                "Unmatched owner or registered output scope differs")
        hashes.add(key[1])
        targets[path] = {"id": identifier, "name": owner["name"], "version": owner["version"],
                         "active_profile": owner["active_profile"], "nar_hash": registered["nar_hash"], "nar_size": registered["nar_size"]}
    require(len(targets) == 126 and sum(row["active_profile"] for row in targets.values()) == 62, "Unmatched output inventory differs")
    return targets


def published_fields(raw, expected, transport):
    if not raw or not raw.endswith(b"\n") or any(byte != 10 and not 32 <= byte <= 126 for byte in raw):
        return None
    fields = {}
    for line in raw.decode("ascii")[:-1].split("\n"):
        name, separator, value = line.partition(": ")
        if not separator or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", name) or (name in fields and name != "Sig"):
            return None
        fields.setdefault(name, []).append(value)
    store_path = fields.get("StorePath", [None])[0]
    nar_hash = fields.get("NarHash", [""])[0]
    nar_size = fields.get("NarSize", [""])[0]
    compression = fields.get("Compression", [None])[0]
    object_path = fields.get("URL", [None])[0]
    file_hash = fields.get("FileHash", [""])[0]
    file_size = fields.get("FileSize", [""])[0]
    references = fields.get("References", [""])[0]
    references = references.split(" ") if references else []
    deriver = fields.get("Deriver", ["unknown-deriver"])[0]
    address = fields.get("CA", [None])[0]
    path_pattern = transport["STORE_PATH"]
    if (store_path != expected or not all(transport["NIX_SHA256"].fullmatch(digest) for digest in (nar_hash, file_hash))
            or not all(re.fullmatch(r"[1-9][0-9]{0,19}", size) and int(size) < 2**64 for size in (nar_size, file_size))
            or compression not in ARCHIVE_SUFFIX
            or object_path not in {f"nar/{digest[7:]}.nar.{ARCHIVE_SUFFIX[compression]}" for digest in (nar_hash, file_hash)}
            or references != sorted(set(references))
            or not all(path_pattern.fullmatch("/nix/store/" + ref) for ref in references)
            or (deriver != "unknown-deriver" and (not path_pattern.fullmatch("/nix/store/" + deriver) or not deriver.endswith(".drv")))
            or (address is not None and (address != "fixed:r:" + nar_hash or references))
            or not all(map(transport["supported_signature"], fields.get("Sig", ())))):
        return None
    return {"store_path": store_path, "nar_hash_nix32": nar_hash, "nar_size": int(nar_size),
            "references": references, "references_field_present": "References" in fields,
            "compression": compression, "object": object_path, "file_hash": file_hash, "file_size": int(file_size),
            "content_address": address, "signatures": fields.get("Sig", []),
            "advertised_deriver": None if deriver == "unknown-deriver" else "/nix/store/" + deriver}


def valid_http_metadata(status, size, headers):
    if status is None:
        return size is None and headers is None
    if type(status) is not int or not 0 <= status <= 999 or type(size) is not int or not 0 <= size < 10**16:
        return False
    return headers is None or (
        isinstance(headers, dict) and headers.keys() == HEADER_KEYS | {"version"}
        and headers["version"] in {"0", "1.0", "1.1", "2", "3"}
        and all(headers[key] is None or (isinstance(headers[key], str) and re.fullmatch(r"[ -~]{0,256}", headers[key]))
                for key in HEADER_KEYS)
    )


def observe_descriptor(row, request, target, cache, transport):
    origin, path = request
    host = transport["ORIGINS"][origin][0]
    path_hash = transport["STORE_PATH"].fullmatch(path)[1]
    require((row["origin"], row["store_path"], row["url"]) == (origin, path, f"{host}/{path_hash}.narinfo"),
            "Cache response belongs to a different request")
    timestamp = row["observed_at_utc"]
    observed = datetime.fromisoformat(timestamp)
    require(observed.tzinfo == timezone.utc and observed.isoformat() == timestamp, "Cache response timestamp differs")
    raw = None
    if BODY_KEYS & row.keys():
        limit = transport["BODY_LIMIT"]
        require(BODY_KEYS <= row.keys() and isinstance(row["body_base64"], str) and type(row["body_bytes"]) is int
                and len(row["body_base64"]) <= (limit + 2) // 3 * 4, "Incomplete or oversized cache response body")
        raw = b64decode(row["body_base64"], validate=True)
    exit_code, status, size, headers = (row[key] for key in ("curl_exit", "http_status", "curl_transfer_bytes", "headers"))
    require(valid_http_metadata(status, size, headers), "Invalid cache HTTP metadata")
    wire = transport["response"](path, exit_code, status, raw, size, headers)
    expected_keys = REQUEST_KEYS | wire.keys()
    if exit_code is None:
        require(row.get("transport_error") in {"process_timeout", "launch_failed"} and status is None
                and size is None and headers is None and raw is None, "Invalid cache process failure record")
        expected_keys.add("transport_error")
    else:
        require(type(exit_code) is int, "Invalid cache process exit code")
    require(row.keys() == expected_keys and all(row[key] == value for key, value in wire.items()),
            "Cache response transport record differs")
    if wire["state"] not in {"descriptor_present", "descriptor_unrecognized"}:
        return row
    media_type = (row["headers"]["content_type"] or "").lower()
    supported_type = media_type == "text/x-nix-narinfo" or (origin == "nixos" and media_type == "binary/octet-stream")
    fields = published_fields(raw, path, transport) if supported_type else None
    if fields is None:
        return {**row, "state": "descriptor_unrecognized"}
    state = "descriptor_present"
    if target is not None:
        expected_hash = "sha256:" + cache["nix32"](bytes.fromhex(target["nar_hash"][7:]))
        matches = fields["nar_hash_nix32"] == expected_hash and fields["nar_size"] == target["nar_size"]
        state = "registry_nar_match" if matches else "registry_nar_differs"
    return {**row, "state": state, "published_descriptor": fields}


def survey(evidence):
    cache = reviewed_cache(evidence / "P0-05-postgres-cached-recipes" / "verify.py")
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", TRANSPORT)
    owner_index = evidence / "P0-05-postgres-unresolved-owner-index" / "verification.json"
    store_index = evidence / "P0-05-postgres-nix-closure" / "store-index.json"
    targets = output_targets(cache["decode_receipt"](pinned_file(owner_index, OWNER_INDEX)),
                             cache["decode_receipt"](pinned_file(store_index, STORE_INDEX)), transport["STORE_PATH"])
    destinations = transport["ORIGINS"]
    version = transport["curl_version"]()
    controls = [(origin, path) for origin, (_, path) in destinations.items()]
    requests = [(origin, path) for origin in destinations for path in sorted(targets)]
    schedule = controls + requests
    with ThreadPoolExecutor(max_workers=4) as workers:
        responses = list(workers.map(lambda pair: transport["probe"](*pair), schedule))
    require(len(responses) == len(schedule), "Incomplete cache response inventory")
    verified = [observe_descriptor(row, request, targets.get(request[1]), cache, transport)
                for request, row in zip(schedule, responses)]
    observations = verified[len(controls):]
    return {"owner_index_sha256": OWNER_INDEX, "store_index_sha256": STORE_INDEX, "curl_version": version,
            "output_count": len(targets), "owners_by_path": targets, "positive_controls": verified[:len(controls)],
            "observations": observations, "state_counts": {origin: dict(Counter(row["state"] for row in observations if row["origin"] == origin))
                                                          for origin in destinations}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(json.dumps(survey(Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
