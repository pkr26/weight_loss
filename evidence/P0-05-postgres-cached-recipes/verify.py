"""Recover pinned PostgreSQL derivations through signed NixOS cache evidence."""

import argparse
from base64 import b64decode, b64encode
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
import lzma
from math import isfinite
import os
from pathlib import Path
import re
import subprocess
import tempfile


DISCOVERY = "2d16048f45b7688dac86caaf8e4727d989f1d2b55360950296e5e82ec5950104"
DISCOVERY_TOOL = "af8a449c4ad586b3b9148894c97ec9e3df0a7aae8aead56aaca7e14f89e2a271"
COORD_TOOL = "0b11aba262c2d22250a6e13e4c7556c64d0e0cd602803092ad62d0f41af381a0"
NAR_TOOL = "74b1f324e3a6df8bb91ebd4ba9ee6365d312c9ec5228495f58e74733235e9409"
SIGNATURE_TOOL = "f4b35293c8695cc883b393f726c24d98b71b699f82787579fc786884974ce4ae"
CACHE_ORIGIN = "https://cache.nixos.org"
CACHE_KEY_ID = "cache.nixos.org-1"
CACHE_PUBLIC_KEY = "6NCHdD59X431o0gWypbMrAURkbJ16ZPMQFGspcDShjY="
NIX32 = "0123456789abcdfghijklmnpqrsvwxyz"
STORE = "/nix/store/"
MAX_COMPRESSED = 1024 * 1024
MAX_NAR = 2 * MAX_COMPRESSED
MAX_RECEIPT = 36 * MAX_COMPRESSED
RESPONSE_HEADERS = {"version", "content_type", "content_encoding", "content_length", "transfer_encoding", "content_range"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_reviewed(path, digest):
    source = path.read_bytes()
    require(sha256(source).hexdigest() == digest, "Changed reviewed evidence reader")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), module)
    return module


def nix32(data):
    number = int.from_bytes(data, "little")
    return "".join(NIX32[(number >> (i * 5)) & 31] for i in reversed(range((len(data) * 8 + 4) // 5)))


def hash_from_nix32(value):
    require(re.fullmatch(r"sha256:[01][0-9abcdfghijklmnpqrsvwxyz]{51}", value) is not None, "Invalid Nix SHA-256")
    number = 0
    for character in value[7:]:
        number = number * 32 + NIX32.index(character)
    return number.to_bytes(32, "little")


def text_store_path(file_name, raw_hash, references):
    kind = ":".join(["text", *references])
    digest = sha256(f"{kind}:sha256:{raw_hash.hex()}:{STORE[:-1]}:{file_name}".encode("ascii")).digest()
    folded = bytearray(20)
    for index, value in enumerate(digest):
        folded[index % len(folded)] ^= value
    return STORE + nix32(folded) + "-" + file_name


def decode_descriptor(row, transport):
    path = row["store_path"]
    raw = b64decode(row["body_base64"], validate=True)
    outcome = transport["response"](path, row["curl_exit"], row["http_status"], raw, row["curl_transfer_bytes"], row["headers"])
    require(outcome["state"] == "descriptor_present" and all(row[key] == value for key, value in outcome.items()),
            "Stored NixOS descriptor response differs")
    fields = dict(line.split(": ", 1) for line in raw.decode("ascii").splitlines())
    references = [STORE + item for item in fields["References"].split()]
    signer, separator, signature = fields["Sig"].partition(":")
    require(sum(line.startswith(b"Sig: ") for line in raw.splitlines()) == 1 and separator and signer == CACHE_KEY_ID,
            "Unexpected NixOS cache signer")
    expected = outcome["descriptor"]
    file_hash = hash_from_nix32(expected["file_hash_nix32"])
    nar_hash = hash_from_nix32(expected["nar_hash_nix32"])
    name = path.rsplit("/", 1)[-1][33:]
    require(fields["CA"].startswith("text:") and path not in references and fields["Compression"] == "xz"
            and 0 < expected["file_size"] <= MAX_COMPRESSED and 0 < expected["nar_size"] <= MAX_NAR
            and text_store_path(name, hash_from_nix32(fields["CA"][5:]), references) == path,
            "Cache descriptor does not identify the expected text store object")
    fingerprint = ";".join(("1", path, expected["nar_hash_nix32"], str(expected["nar_size"]), ",".join(references)))
    return {"store_path": path, "name": name, "references": references, "fingerprint": fingerprint, "signature": signature,
            "url": CACHE_ORIGIN + "/" + expected["object"], "nar_sha256": nar_hash.hex(), "file_sha256": file_hash.hex(),
            "nar_size": expected["nar_size"], "file_size": expected["file_size"], "text_address": fields["CA"],
            "descriptor_body_sha256": sha256(raw).hexdigest()}


def recipe_inventory(evidence, transport):
    scope = evidence / "P0-05-postgres-missing-derivations"
    raw = gzip.decompress((scope / "observations.json.gz").read_bytes())
    require(sha256(raw).hexdigest() == DISCOVERY, "Changed reviewed cache discovery observation")
    discovery = json.loads(raw)
    owners = transport["targets"](transport["coordinates"](evidence))
    require(owners == discovery["owners_by_derivation"], "Cache descriptor owner scope differs")
    candidates = {}
    for row in discovery["observations"]:
        if row["origin"] != "nixos" or row["state"] != "descriptor_present":
            continue
        path = row["store_path"]
        require(path in owners and path not in candidates, "Invalid recipe candidate path")
        candidates[path] = {**decode_descriptor(row, transport), "owners": owners[path]}
    require(len(candidates) == 25 and sum(len(spec["owners"]) for spec in candidates.values()) == 38,
            "NixOS recipe candidate inventory differs")
    return candidates


def verified_signatures(candidates, proof):
    source = proof.read_bytes()
    require(sha256(source).hexdigest() == SIGNATURE_TOOL, "Changed reviewed CryptoKit source")
    requests = [{"id": spec["store_path"], "message": b64encode(spec["fingerprint"].encode("ascii")).decode("ascii"),
                 "signature": spec["signature"]} for spec in candidates.values()]
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        snapshot = root / "check-signatures.swift"
        snapshot.write_bytes(source)
        result = subprocess.run(["/usr/bin/swift", "-module-cache-path", str(root / "modules"), str(snapshot)],
                                input=json.dumps({"publicKey": CACHE_PUBLIC_KEY, "requests": requests}).encode(),
                                capture_output=True, check=False, timeout=90, env={"LC_ALL": "C"})
    require(result.returncode == 0, "CryptoKit cache signature verifier failed")
    verdicts = json.loads(result.stdout)
    require(verdicts == [{"id": spec["store_path"], "valid": True} for spec in candidates.values()]
            and all(type(item["valid"]) is bool for item in verdicts), "NixOS cache signature did not verify")


def fetch(spec, transport):
    target = spec["url"]
    receipt = {"store_path": spec["store_path"], "url": target, "observed_at_utc": datetime.now(timezone.utc).isoformat()}
    with tempfile.TemporaryDirectory() as scratch:
        output = Path(scratch) / "compressed"
        try:
            process = subprocess.run([
                transport["CURL"], "-q", "--silent", "--show-error", "--noproxy", "*", "--proto", "=https",
                "--max-time", "15", "--connect-timeout", "6", "--max-filesize", str(spec["file_size"]),
                "--header", "Accept-Encoding: identity", "--output", str(output), "--write-out", transport["WRITE_OUT"],
                "--", target,
            ], check=False, capture_output=True, timeout=20, env=transport["CURL_ENV"])
        except (OSError, subprocess.TimeoutExpired) as error:
            reason = "process_timeout" if isinstance(error, subprocess.TimeoutExpired) else "launch_failed"
            return {**receipt, "curl_exit": None, "http_status": None, "transfer_bytes": None, "headers": None,
                    "transport_error": reason}
        status, size, headers = transport["http_metadata"](process.stdout)
        receipt.update({"curl_exit": process.returncode, "http_status": status, "transfer_bytes": size, "headers": headers})
        if process.returncode == 0 and status == 200 and size == spec["file_size"] and output.is_file():
            with output.open("rb") as source:
                receipt["compressed_base64"] = b64encode(source.read(spec["file_size"] + 1)).decode("ascii")
        return receipt


def acquisition(candidates, transport):
    version = transport["curl_version"]()
    with ThreadPoolExecutor(max_workers=4) as workers:
        observations = list(workers.map(lambda spec: fetch(spec, transport), candidates.values()))
    return {"discovery_sha256": DISCOVERY, "curl_version": version, "observations": observations}


def extract_recipe(compressed, spec, nar_reader):
    require(len(compressed) == spec["file_size"] and sha256(compressed).hexdigest() == spec["file_sha256"],
            "Compressed cache object differs")
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=32 * MAX_COMPRESSED)
    raw = decoder.decompress(compressed, max_length=spec["nar_size"] + 1)
    require(decoder.eof and not decoder.unused_data and len(raw) == spec["nar_size"]
            and sha256(raw).hexdigest() == spec["nar_sha256"], "Signed NAR bytes differ")
    reader = nar_reader(raw)
    for token in (b"nix-archive-1", b"(", b"type", b"regular", b"contents"):
        reader.expect(token)
    recipe = reader.field()
    reader.expect(b")")
    require(recipe and reader.stream.tell() == len(raw), "NAR is not a single plain recipe file")
    raw_hash = sha256(recipe).digest()
    require("text:sha256:" + nix32(raw_hash) == spec["text_address"]
            and text_store_path(spec["name"], raw_hash, spec["references"]) == spec["store_path"],
            "Recipe text content address differs")
    return recipe


def complete_download(record, spec, transport):
    headers = record.get("headers")
    stamp = record.get("observed_at_utc")
    size = spec["file_size"]
    if ("transport_error" in record or record.get("url") != spec["url"]
            or type(record.get("curl_exit")) is not int or record["curl_exit"] != 0
            or type(record.get("http_status")) is not int or record["http_status"] != 200
            or type(record.get("transfer_bytes")) is not int or record["transfer_bytes"] != size
            or not isinstance(stamp, str) or not isinstance(headers, dict) or headers.keys() != RESPONSE_HEADERS
            or not all(value is None or isinstance(value, str) and re.fullmatch(r"[ -~]{0,256}", value) for value in headers.values())
            or headers["content_type"] != "application/x-nix-nar" or "compressed_base64" not in record):
        return False
    try:
        timestamp = datetime.fromisoformat(stamp)
    except ValueError:
        return False
    return timestamp.tzinfo == timezone.utc and transport["supported_framing"](headers, size)


def decode_receipt(raw):
    def unique_fields(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "Duplicate recipe response field")
        return result

    def reject_constant(value):
        raise ValueError(f"Unsupported recipe response number {value}")

    def finite_decimal(value):
        result = float(value)
        require(isfinite(result), "Recipe response number exceeds its range")
        return result

    return json.loads(raw, object_pairs_hook=unique_fields, parse_constant=reject_constant, parse_float=finite_decimal)


def verify_results(candidates, downloads, transport, reader, nar_reader):
    require(isinstance(downloads, dict), "Recipe response receipt is not an object")
    recorded_version = downloads.get("curl_version")
    version = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", recorded_version) if isinstance(recorded_version, str) else None
    require(downloads.get("discovery_sha256") == DISCOVERY and version is not None and tuple(map(int, version.groups())) >= (8, 4, 0),
            "Unexpected recipe download scope")
    entries = downloads.get("observations")
    require(isinstance(entries, list) and all(isinstance(row, dict) and isinstance(row.get("store_path"), str) for row in entries),
            "Malformed recipe download inventory")
    observations = {row["store_path"]: row for row in entries}
    require(observations.keys() == candidates.keys() and len(observations) == len(entries),
            "Recipe download inventory differs")
    results = {}
    for path, spec in sorted(candidates.items()):
        fetch_record = observations[path]
        row = {"owners": spec["owners"], "descriptor_body_sha256": spec["descriptor_body_sha256"], "signer": CACHE_KEY_ID,
               "signed_fingerprint_sha256": sha256(spec["fingerprint"].encode("ascii")).hexdigest(),
               "file_sha256": spec["file_sha256"], "file_size": spec["file_size"], "nar_sha256": spec["nar_sha256"],
               "nar_size": spec["nar_size"], "text_address": spec["text_address"], "references": spec["references"],
               "http_status": fetch_record.get("http_status"), "curl_exit": fetch_record.get("curl_exit")}
        results[path] = row
        if not complete_download(fetch_record, spec, transport):
            row["state"] = "download_unconfirmed"
            continue
        try:
            encoded_body = fetch_record["compressed_base64"]
            require(isinstance(encoded_body, str) and len(encoded_body) == 4 * ((spec["file_size"] + 2) // 3),
                    "Compressed source receipt size differs")
            body = b64decode(encoded_body, validate=True)
            require(b64encode(body).decode("ascii") == encoded_body, "Compressed source receipt encoding differs")
            recipe = extract_recipe(body, spec, nar_reader)
            outputs, dependencies, inputs, _ = reader["parse_derivation"](recipe, hash_from_nix32(spec["text_address"][5:]).hex())
            require(len(inputs) == len(set(inputs)) and sorted(set(dependencies).union(inputs)) == spec["references"],
                    "Recipe input references differ from signed cache references")
            require(all(sum(output[0] == owner["store_path"] for output in outputs.values()) == 1 for owner in spec["owners"]),
                    "Recovered recipe outputs do not match registered owners")
        except (ValueError, SyntaxError, TypeError, RecursionError, lzma.LZMAError):
            row["state"] = "recipe_verification_failed"
            continue
        row.update({"state": "recipe_verified", "recipe_sha256": sha256(recipe).hexdigest(), "recipe_bytes": len(recipe),
                    "output_names": sorted(outputs), "platform": "aarch64-linux"})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--download", type=Path, help="acquire objects and write a new response receipt")
    source.add_argument("--responses", type=Path, help="replay an existing plain or gzip response receipt")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    evidence = here.parent
    try:
        transport = load_reviewed(evidence / "P0-05-postgres-missing-derivations" / "discover.py", DISCOVERY_TOOL)
        coord = load_reviewed(evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", COORD_TOOL)
        reader = load_reviewed(evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
        nar = load_reviewed(evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", NAR_TOOL)
        candidates = recipe_inventory(evidence, transport)
        verified_signatures(candidates, here / "check-signatures.swift")
        if args.download is not None:
            require(not os.path.lexists(args.download), "Recipe download receipt already exists")
            with tempfile.NamedTemporaryFile(dir=args.download.parent) as pending:
                receipt = acquisition(candidates, transport)
                raw = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
                pending.write(raw)
                pending.flush()
                os.fsync(pending.fileno())
                os.link(pending.name, args.download)
        else:
            opener = gzip.open if args.responses.suffix == ".gz" else open
            with opener(args.responses, "rb") as replay:
                raw = replay.read(MAX_RECEIPT + 1)
            require(len(raw) <= MAX_RECEIPT, "Recipe response receipt exceeds its bound")
            receipt = decode_receipt(raw)
        rows = verify_results(candidates, receipt, transport, reader, nar["NarReader"])
        count = sum(row["state"] == "recipe_verified" for row in rows.values())
        result = {"discovery_sha256": DISCOVERY, "download_observations_sha256": sha256(raw).hexdigest(),
                  "verified_cache_signatures": len(candidates), "verified_recipes": count,
                  "verified_owners": sum(len(row["owners"]) for row in rows.values() if row["state"] == "recipe_verified"),
                  "recipes": rows}
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        if count != len(candidates):
            parser.exit(2, "Some cached recipes remain unverified\n")
    except (OSError, EOFError, ValueError, KeyError, RecursionError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
