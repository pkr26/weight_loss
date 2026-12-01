"""Observe descriptors for exact PostgreSQL image derivations absent on disk."""

import argparse
from base64 import b64encode
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile


COORDINATES = "36478a5c145675f46a89ca74a64dd26d11a29367414bc33393afe9aca616fff1"
NIX32 = "0-9abcdfghijklmnpqrsvwxyz"
STORE_PATH = re.compile(rf"/nix/store/([{NIX32}]{{32}})-[A-Za-z0-9+._?=-]+")
NIX_SHA256 = re.compile(rf"sha256:[01][{NIX32}]{{51}}")
ORIGINS = {
    "nixos": ("https://cache.nixos.org", "/nix/store/z7c2kqbk0jk2f1hknycri991q5zpbv8a-source"),
    "supabase": ("https://nix-postgres-artifacts.s3.amazonaws.com", "/nix/store/axzw4y8zm4i1q6kay5rgkqavn2p1lzll-postgresql-17.6"),
}
BODY_LIMIT = 16 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def coordinates(evidence):
    path = evidence / "P0-05-postgres-nix-source-coordinates" / "verification.json.gz"
    raw = gzip.decompress(path.read_bytes())
    require(sha256(raw).hexdigest() == COORDINATES, "Changed reviewed source coordinate evidence")
    return json.loads(raw)


def targets(report):
    grouped = defaultdict(list)
    outputs = set()
    for identifier, owner in report["owners"].items():
        if owner["state"] != "registered_deriver_absent":
            continue
        drv = owner["deriver"]
        path = owner["store_path"]
        require(owner["id"] == identifier and owner["active_profile"] is True and owner["sources"] == []
                and isinstance(path, str) and STORE_PATH.fullmatch(path) and path not in outputs
                and isinstance(drv, str) and STORE_PATH.fullmatch(drv) and drv.endswith(".drv"),
                "Invalid missing derivation owner")
        outputs.add(path)
        grouped[drv].append({"id": identifier, "name": owner["name"], "version": owner["version"], "store_path": path})
    require(len(outputs) == 72 and len(grouped) == 56 and len({STORE_PATH.fullmatch(path)[1] for path in grouped}) == 56,
            "Missing derivation inventory differs")
    return {drv: sorted(owners, key=lambda owner: owner["id"]) for drv, owners in sorted(grouped.items())}


def descriptor_fields(body, expected):
    if not body or not body.endswith(b"\n") or any(byte != 10 and not 32 <= byte <= 126 for byte in body):
        return None
    fields = {}
    for line in body.decode("ascii")[:-1].split("\n"):
        key, separator, value = line.partition(": ")
        if not separator or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", key) or (key in fields and key != "Sig"):
            return None
        fields.setdefault(key, []).append(value)
    mandatory = {"StorePath", "NarHash", "NarSize", "FileHash", "FileSize", "URL", "References"}
    if not mandatory <= fields.keys() or fields["StorePath"] != [expected]:
        return None
    sizes = [fields[name][0] for name in ("NarSize", "FileSize")]
    relative = fields["URL"][0]
    references = fields["References"][0].split(" ") if fields["References"][0] else []
    if (not all(NIX_SHA256.fullmatch(fields[name][0]) for name in ("NarHash", "FileHash"))
            or not all(re.fullmatch(r"[1-9][0-9]{0,19}", size) and int(size) < 2**64 for size in sizes)
            or not re.fullmatch(rf"nar/[A-Za-z0-9._-]+(?:\?sha256=[01][{NIX32}]{{51}})?", relative)
            or relative.split("?", 1)[0].rsplit("/", 1)[-1] in (".", "..")
            or references != sorted(set(references))
            or not all(STORE_PATH.fullmatch("/nix/store/" + ref) for ref in references)):
        return None
    return {"store_path": expected, "nar_hash_nix32": fields["NarHash"][0],
            "nar_size": int(sizes[0]), "object": relative, "file_hash_nix32": fields["FileHash"][0],
            "file_size": int(sizes[1]), "reference_count": len(references)}


def response(expected, exit_code, http_status, body, size):
    complete = (type(exit_code) is int and exit_code == 0 and type(http_status) is int and 200 <= http_status <= 599
                and type(size) is int and isinstance(body, bytes) and size == len(body) <= BODY_LIMIT)
    if not complete:
        return {"state": "transport_unconfirmed"}
    evidence = {"body_bytes": len(body), "body_sha256": sha256(body).hexdigest(),
                "body_base64": b64encode(body).decode("ascii")}
    if http_status == 200:
        fields = descriptor_fields(body, expected)
        if fields is not None:
            return {**evidence, "state": "descriptor_present", "descriptor": fields}
        return {**evidence, "state": "descriptor_unrecognized"}
    return {**evidence, "state": {403: "access_denied", 404: "not_found", 429: "rate_limited"}.get(http_status, "http_error")}


def probe(origin, path):
    host = ORIGINS[origin][0]
    target = STORE_PATH.fullmatch(path)
    require(target is not None, "Invalid probe store path")
    url = f"{host}/{target[1]}.narinfo"
    receipt = {"origin": origin, "store_path": path, "url": url, "observed_at_utc": datetime.now(timezone.utc).isoformat()}
    with tempfile.TemporaryDirectory() as scratch:
        output = Path(scratch) / "body"
        try:
            result = subprocess.run([
                "/usr/bin/curl", "-q", "--silent", "--show-error", "--noproxy", "*", "--proto", "=https",
                "--max-time", "15", "--connect-timeout", "6", "--max-filesize", str(BODY_LIMIT),
                "--header", "Accept-Encoding: identity", "--output", str(output),
                "--write-out", "%{response_code} %{size_download}", "--", url,
            ], check=False, capture_output=True, timeout=20)
        except subprocess.TimeoutExpired:
            return {**receipt, "curl_exit": None, "http_status": None, "curl_transfer_bytes": None,
                    "state": "transport_unconfirmed"}
        status_line = re.fullmatch(rb"([0-9]{3}) ([0-9]{1,16})", result.stdout)
        status, size = map(int, status_line.groups()) if status_line is not None else (None, None)
        body = None
        if result.returncode == 0 and size is not None and size <= BODY_LIMIT and output.is_file():
            with output.open("rb") as stream:
                body = stream.read(BODY_LIMIT + 1)
        return {**receipt, "curl_exit": result.returncode, "http_status": status, "curl_transfer_bytes": size,
                **response(path, result.returncode, status, body, size)}


def collect(report):
    groups = targets(report)
    requests = [(key, path) for key in ORIGINS for path in groups]
    controls = [(key, path) for key, (_, path) in ORIGINS.items()]
    with ThreadPoolExecutor(max_workers=4) as workers:
        observations = list(workers.map(lambda pair: probe(*pair), controls + requests))
    positive_controls = observations[:len(controls)]
    discoveries = observations[len(controls):]
    return {"coordinate_report_sha256": COORDINATES, "owner_count": sum(map(len, groups.values())),
            "derivation_count": len(groups), "owners_by_derivation": groups, "positive_controls": positive_controls,
            "observations": discoveries,
            "state_counts": {key: dict(Counter(row["state"] for row in discoveries if row["origin"] == key)) for key in ORIGINS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        report = coordinates(Path(__file__).resolve().parents[1])
        print(json.dumps(collect(report), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
