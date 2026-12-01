"""Observe descriptors for exact PostgreSQL image derivations absent on disk."""

import argparse
from base64 import b64decode, b64encode
from binascii import Error as Base64Error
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
CURL = "/usr/bin/curl"
CURL_ENV = {"LC_ALL": "C"}
WRITE_OUT = "%{response_code} %{size_download} %{http_version}\n%{header_json}"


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


def supported_signature(value):
    key, separator, encoded = value.partition(":")
    if not separator or not re.fullmatch(r"[A-Za-z0-9._-]{1,128}", key):
        return False
    try:
        signature = b64decode(encoded, validate=True)
    except Base64Error:
        return False
    return len(signature) == 64 and b64encode(signature).decode("ascii") == encoded


def descriptor_fields(body, expected):
    if not body or not body.endswith(b"\n") or any(byte != 10 and not 32 <= byte <= 126 for byte in body):
        return None
    fields = {}
    for line in body.decode("ascii")[:-1].split("\n"):
        key, separator, value = line.partition(": ")
        if not separator or not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*", key) or (key in fields and key != "Sig"):
            return None
        fields.setdefault(key, []).append(value)
    mandatory = {"StorePath", "NarHash", "NarSize", "FileHash", "FileSize", "URL", "References", "Compression"}
    if not mandatory <= fields.keys() or fields["StorePath"] != [expected] or fields["Compression"] != ["xz"]:
        return None
    sizes = [fields[name][0] for name in ("NarSize", "FileSize")]
    relative = fields["URL"][0]
    references = fields["References"][0].split(" ") if fields["References"][0] else []
    deriver = fields.get("Deriver", ["unknown-deriver"])[0]
    address = fields.get("CA", [None])[0]
    if (not all(NIX_SHA256.fullmatch(fields[name][0]) for name in ("NarHash", "FileHash"))
            or not all(re.fullmatch(r"[1-9][0-9]{0,19}", size) and int(size) < 2**64 for size in sizes)
            or relative != f"nar/{fields['FileHash'][0].removeprefix('sha256:')}.nar.xz"
            or references != sorted(set(references))
            or not all(STORE_PATH.fullmatch("/nix/store/" + ref) for ref in references)
            or (deriver != "unknown-deriver" and (not STORE_PATH.fullmatch("/nix/store/" + deriver) or not deriver.endswith(".drv")))
            or (address is not None and not re.fullmatch(rf"text:{NIX_SHA256.pattern}", address)
                and (address != "fixed:r:" + fields["NarHash"][0] or references))
            or not all(map(supported_signature, fields.get("Sig", ())))):
        return None
    return {"store_path": expected, "nar_hash_nix32": fields["NarHash"][0],
            "nar_size": int(sizes[0]), "object": relative, "file_hash_nix32": fields["FileHash"][0],
            "file_size": int(sizes[1]), "reference_count": len(references)}


def http_metadata(content):
    headline, _, json_headers = content.partition(b"\n")
    status_line = re.fullmatch(rb"([0-9]{3}) ([0-9]{1,16}) (1\.[01]|2|3|0)", headline)
    if status_line is None:
        return None, None, None
    status, size = map(int, status_line.groups()[:2])
    if not json_headers.lstrip().startswith(b"{"):
        return status, size, None
    try:
        pairs = json.loads(json_headers, object_pairs_hook=list)
        headers = {name.lower(): values for name, values in pairs}
    except (AttributeError, TypeError, UnicodeError, ValueError, RecursionError):
        return status, size, None
    if len(headers) != len(pairs):
        return status, size, None
    fields = {}
    for name in ("content-type", "content-encoding", "content-length", "transfer-encoding", "content-range"):
        values = headers.get(name)
        if name in headers and (not isinstance(values, list) or len(values) != 1 or not isinstance(values[0], str)
                or not re.fullmatch(r"[ -~]{0,256}", values[0])):
            return status, size, None
        fields[name.replace("-", "_")] = values[0] if values is not None else None
    return status, size, {"version": status_line[3].decode("ascii"), **fields}


def supported_framing(headers, size):
    version = headers["version"]
    encoding = headers["content_encoding"]
    if (version not in {"1.0", "1.1", "2", "3"} or (encoding is not None and encoding.lower() != "identity")
            or headers["content_range"] is not None):
        return False
    length = headers["content_length"]
    transfer = headers["transfer_encoding"]
    if transfer is not None:
        return version == "1.1" and transfer.lower() == "chunked" and length is None
    if length is not None:
        return re.fullmatch(r"[0-9]{1,16}", length) is not None and int(length) == size
    return version in {"2", "3"}


def response(expected, exit_code, http_status, body, size, headers):
    complete = (type(exit_code) is int and exit_code == 0 and type(http_status) is int and 200 <= http_status <= 599
                and type(size) is int and isinstance(body, bytes) and size == len(body) <= BODY_LIMIT
                and headers is not None and supported_framing(headers, size))
    if not complete:
        return {"state": "transport_unconfirmed"}
    evidence = {"body_bytes": len(body), "body_sha256": sha256(body).hexdigest(),
                "body_base64": b64encode(body).decode("ascii")}
    if http_status == 200:
        media_type = (headers["content_type"] or "").lower()
        fields = descriptor_fields(body, expected) if media_type == "text/x-nix-narinfo" else None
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
                CURL, "-q", "--silent", "--show-error", "--noproxy", "*", "--proto", "=https",
                "--max-time", "15", "--connect-timeout", "6", "--max-filesize", str(BODY_LIMIT),
                "--header", "Accept-Encoding: identity", "--output", str(output),
                "--write-out", WRITE_OUT, "--", url,
            ], check=False, capture_output=True, timeout=20, env=CURL_ENV)
        except (OSError, subprocess.TimeoutExpired) as error:
            reason = "process_timeout" if isinstance(error, subprocess.TimeoutExpired) else "launch_failed"
            return {**receipt, "curl_exit": None, "http_status": None, "curl_transfer_bytes": None,
                    "headers": None, "state": "transport_unconfirmed", "transport_error": reason}
        status, size, headers = http_metadata(result.stdout)
        body = None
        if result.returncode == 0 and size is not None and size <= BODY_LIMIT and output.is_file():
            with output.open("rb") as stream:
                body = stream.read(BODY_LIMIT + 1)
        return {**receipt, "curl_exit": result.returncode, "http_status": status, "curl_transfer_bytes": size, "headers": headers,
                **response(path, result.returncode, status, body, size, headers)}


def curl_version():
    result = subprocess.run([CURL, "-q", "--version"], check=False, capture_output=True, timeout=5, env=CURL_ENV)
    match = re.match(rb"curl (([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})) ", result.stdout)
    require(result.returncode == 0 and match is not None and tuple(map(int, match.groups()[1:])) >= (8, 4, 0),
            "curl 8.4.0 or newer is required for a bounded transfer")
    return match[1].decode("ascii")


def collect(report):
    groups = targets(report)
    version = curl_version()
    requests = [(key, path) for key in ORIGINS for path in groups]
    controls = [(key, path) for key, (_, path) in ORIGINS.items()]
    with ThreadPoolExecutor(max_workers=4) as workers:
        observations = list(workers.map(lambda pair: probe(*pair), controls + requests))
    positive_controls = observations[:len(controls)]
    discoveries = observations[len(controls):]
    return {"coordinate_report_sha256": COORDINATES, "curl_version": version, "owner_count": sum(map(len, groups.values())),
            "derivation_count": len(groups), "owners_by_derivation": groups, "positive_controls": positive_controls,
            "observations": discoveries,
            "state_counts": {key: dict(Counter(row["state"] for row in discoveries if row["origin"] == key)) for key in ORIGINS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        report = coordinates(Path(__file__).resolve().parents[1])
        print(json.dumps(collect(report), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
