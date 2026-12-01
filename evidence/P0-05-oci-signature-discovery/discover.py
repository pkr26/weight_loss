"""Observe public publisher-artifact locations for the locked Supabase images."""

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
from http.client import HTTPException
import json
from pathlib import Path
import re
import time
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener


ORIGIN = "https://public.ecr.aws"
INDEX = "application/vnd.oci.image.index.v1+json"
MANIFEST = "application/vnd.oci.image.manifest.v1+json"
INDEX_TYPES = {INDEX, "application/vnd.docker.distribution.manifest.list.v2+json"}
MEDIA_TYPES = INDEX_TYPES | {MANIFEST, "application/vnd.docker.distribution.manifest.v2+json"}
MAX_BODY = 1024 * 1024
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
MEDIA_NAME = r"[A-Za-z0-9][A-Za-z0-9!#$&^_.+\-]{0,126}"
MEDIA_NAME_PAIR = re.compile(f"{MEDIA_NAME}/{MEDIA_NAME}")
LOCKS = {
    "toolchain.P0-supabase-images.json": "5cc4d0f46508d682729c50b356ba8c6061c0432864b5f7925d9ab7887fe316b3",
    "toolchain.P0-image-license-inventory.json": "35ce22610ead3e18b8ddcb9a0d1e473b923352b67e1063ee62ad266697b93f89",
}


@dataclass(frozen=True)
class Reply:
    status: Optional[int]
    headers: dict
    body: bytes
    problem: Optional[str] = None


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, message, headers, url):
        return None


OPENER = build_opener(NoRedirect)


def read_chunked(stream):
    """Read the plain chunked framing used by ECR, including its final CRLF."""
    body = bytearray()
    for _ in range(4096):
        line = stream.readline(17)
        if not re.fullmatch(rb"[0-9A-Fa-f]{1,14}\r\n", line):
            return b"", "invalid_chunked_response"
        size = int(line[:-2], 16)
        if size == 0:
            if stream.readline(3) != b"\r\n":
                return b"", "invalid_chunked_response"
            return bytes(body), None
        if len(body) + size > MAX_BODY:
            return b"", "response_too_large"
        chunk = stream.read(size)
        if len(chunk) != size or stream.read(2) != b"\r\n":
            return b"", "invalid_chunked_response"
        body.extend(chunk)
    return b"", "too_many_chunks"


def download(path, headers):
    request = Request(ORIGIN + path, headers=headers, method="GET")
    try:
        try:
            response = OPENER.open(request, timeout=20)
        except HTTPError as error:
            response = error
        with response:
            if response.headers.defects:
                return Reply(response.code, {}, b"", "invalid_response_headers")
            single_headers = ("content-type", "docker-content-digest", "retry-after", "content-length",
                              "content-encoding", "transfer-encoding")
            if any(len(response.headers.get_all(name, [])) > 1 for name in single_headers):
                return Reply(response.code, {}, b"", "ambiguous_response_headers")
            received_length = response.headers.get("content-length")
            transfer = response.headers.get("transfer-encoding")
            if response.headers.get("content-encoding", "identity").lower() != "identity":
                return Reply(response.code, {}, b"", "unexpected_content_encoding")
            if received_length is not None:
                if not re.fullmatch(r"[0-9]{1,10}", received_length) or transfer is not None:
                    return Reply(response.code, {}, b"", "invalid_response_length")
                length = int(received_length)
                if length > MAX_BODY:
                    return Reply(response.code, {}, b"", "response_too_large")
                body = response.read(length)
                if len(body) != length:
                    return Reply(response.code, {}, b"", "incomplete_response_body")
            elif transfer is not None and transfer.lower() == "chunked":
                # The stdlib chunk decoder tolerates a missing final trailer boundary.
                raw_response = response.fp if isinstance(response, HTTPError) else response
                if raw_response.version != 11 or raw_response.fp is None:
                    return Reply(response.code, {}, b"", "invalid_chunked_response")
                body, problem = read_chunked(raw_response.fp)
                if problem:
                    return Reply(response.code, {}, b"", problem)
            else:
                return Reply(response.code, {}, b"", "unsupported_response_framing")
            return Reply(response.code, {name.lower(): value for name, value in response.headers.items()}, body)
    except (HTTPException, OSError, URLError):
        return Reply(None, {}, b"", "transport_error")


def fetch(path, token, send, sleep):
    headers = {"Accept": ", ".join(sorted(MEDIA_TYPES | {"application/json"})), "Accept-Encoding": "identity"}
    if token:
        headers["Authorization"] = "Bearer " + token
    attempts = []
    for delay in (1, 3, None):
        response = send(path, headers)
        attempts.append(response.status)
        retry = response.headers.get("retry-after")
        if response.status != 429 or delay is None or response.problem:
            break
        if retry is not None:
            if not re.fullmatch(r"[0-9]{1,2}", retry) or int(retry) > 10:
                break
            delay = max(delay, int(retry))
        sleep(delay)
    return response, attempts


def parse_object(body):
    def unique_keys(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate response key")
        return result

    def reject_constant(value):
        raise ValueError(f"Unsupported JSON number {value}")

    try:
        result = json.loads(body.decode("utf-8"), object_pairs_hook=unique_keys, parse_constant=reject_constant)
    except (RecursionError, UnicodeError, ValueError):
        return {}
    return result if isinstance(result, dict) else {}


def observed(path, response, attempts):
    data = parse_object(response.body)
    failures = data.get("errors", [])
    codes = sorted({item["code"] for item in failures
                    if isinstance(item, dict) and isinstance(item.get("code"), str)
                    and re.fullmatch(r"[A-Z_]{1,48}", item["code"])}) if isinstance(failures, list) else []
    return {
        "path": path,
        "status": response.status,
        "attempt_statuses": attempts,
        "content_type": response.headers.get("content-type", "").split(";", 1)[0].strip(),
        "body_sha256": hashlib.sha256(response.body).hexdigest() if response.status is not None and not response.problem else None,
        "body_bytes": len(response.body),
        "distribution_error_codes": codes,
        "link_header_present": "link" in response.headers,
        "problem": response.problem,
    }


def get(path, token, send, sleep):
    reply, attempts = fetch(path, token, send, sleep)
    return reply, observed(path, reply, attempts)


def manifest(response, media_type, digest=None):
    content_type = response.headers.get("content-type", "").split(";", 1)[0].strip()
    if response.status != 200 or response.problem or content_type not in media_type:
        return {}
    result = parse_object(response.body)
    version = result.get("schemaVersion")
    if type(version) is not int or version != 2 or result.get("mediaType", content_type) != content_type:
        return {}
    calculated = "sha256:" + hashlib.sha256(response.body).hexdigest()
    if response.headers.get("docker-content-digest", calculated) != calculated or (digest and digest != calculated):
        return {}
    if content_type in INDEX_TYPES:
        if descriptors(result) is None:
            return {}
    else:
        layers = result.get("layers")
        if not valid_descriptor(result.get("config")) or not isinstance(layers, list) or not all(map(valid_descriptor, layers)):
            return {}
    return result


def valid_media_name(value):
    return isinstance(value, str) and MEDIA_NAME_PAIR.fullmatch(value) is not None


def valid_descriptor(item):
    return (isinstance(item, dict) and isinstance(item.get("digest"), str) and DIGEST.fullmatch(item["digest"])
            and type(item.get("size")) is int and 0 <= item["size"] < 2**63
            and valid_media_name(item.get("mediaType"))
            and ("artifactType" not in item or valid_media_name(item["artifactType"])))


def descriptors(index):
    items = index.get("manifests")
    if not isinstance(items, list):
        return None
    rows = []
    for item in items:
        if not valid_descriptor(item) or item["size"] == 0:
            return None
        rows.append({key: item[key] for key in ("digest", "size", "mediaType", "artifactType") if key in item})
    return rows if len({item["digest"] for item in rows}) == len(rows) else None


def missing_manifest(response):
    failures = parse_object(response.body).get("errors")
    return (response.status == 404 and not response.problem
            and "link" not in response.headers
            and response.headers.get("content-type", "").split(";", 1)[0].strip() == "application/json"
            and isinstance(failures, list) and len(failures) == 1 and isinstance(failures[0], dict)
            and failures[0].get("code") == "MANIFEST_UNKNOWN")


def discover_referrers(prefix, digest, token, send, sleep):
    path = f"{prefix}/referrers/{digest}"
    reply, evidence = get(path, token, send, sleep)
    observations = [evidence]
    if reply.status == 404 and not reply.problem:
        path = f"{prefix}/manifests/{digest.replace(':', '-')}"
        reply, evidence = get(path, token, send, sleep)
        observations.append(evidence)
        if missing_manifest(reply):
            return observations, [], True
    rows = descriptors(manifest(reply, {INDEX}))
    return observations, rows, rows is not None and "link" not in reply.headers


def known_provenance(prefix, row, expected, locked_manifest, subject_size, token, send, sleep):
    path = f"{prefix}/manifests/{row['digest']}"
    reply, evidence = get(path, token, send, sleep)
    value = manifest(reply, {MANIFEST}, row["digest"])
    expected_empty = "sha256:" + hashlib.sha256(b"{}").hexdigest()
    config = value.get("config", {})
    subject = value.get("subject", {})
    layers = value.get("layers")
    valid = (row["mediaType"] == MANIFEST and len(reply.body) == row["size"] and isinstance(config, dict)
             and config.get("mediaType") == "application/vnd.oci.empty.v1+json"
             and config.get("size") == 2 and config.get("digest") == expected_empty
             and valid_descriptor(subject) and subject.get("digest") == locked_manifest
             and subject.get("size") == subject_size and subject.get("mediaType") == MANIFEST
             and isinstance(layers, list) and len(layers) == 1 and isinstance(layers[0], dict))
    if valid:
        layer = layers[0]
        annotations = layer.get("annotations")
        valid = (layer.get("digest") == expected["statement"] and layer.get("mediaType") == "application/vnd.in-toto+json"
                 and isinstance(annotations, dict) and annotations.get("in-toto.io/predicate-type") == "https://slsa.dev/provenance/v1")
    return {"request": evidence, "expected_provenance_layer": expected["statement"], "matched_known_provenance": valid}


def omit_tokens(value, pattern):
    if isinstance(value, str):
        return pattern.sub("[…]", value)
    if isinstance(value, list):
        return [omit_tokens(item, pattern) for item in value]
    if isinstance(value, dict):
        return {key: omit_tokens(item, pattern) for key, item in value.items()}
    return value


def check_locked_subjects(prefix, image, token, send, sleep):
    replies = {}
    reports = {}
    for kind, media in (("index", INDEX), ("manifest", MANIFEST)):
        reply, evidence = get(f"{prefix}/manifests/{image[kind]}", token, send, sleep)
        replies[kind] = (reply, manifest(reply, {media}, image[kind]))
        reports[kind] = evidence
    index = replies["index"][1]
    platform_reply, platform_manifest = replies["manifest"]
    matches = [item for item in index.get("manifests", []) if item["digest"] == image["manifest"]
               and item["mediaType"] == MANIFEST and isinstance(item.get("platform"), dict)
               and item["platform"].get("os") == "linux" and item["platform"].get("architecture") == "arm64"]
    linked_platform = bool(platform_manifest) and len(matches) == 1 and matches[0]["size"] == len(platform_reply.body)
    config = platform_manifest.get("config", {})
    bound_config = (linked_platform and config.get("digest") == image["config"]
                    and config.get("mediaType") == "application/vnd.oci.image.config.v1+json" and config["size"] > 0)
    return reports, {"index": linked_platform, "manifest": bound_config}


def scan_image(image, provenance, send, sleep, tokens):
    repo = image["repository"]
    prefix = f"/v2/{repo}"
    query = urlencode({"service": "public.ecr.aws", "scope": f"repository:{repo}:pull"})
    auth, attempts = fetch("/token/?" + query, None, send, sleep)
    auth_receipt = {"status": auth.status, "attempt_statuses": attempts, "problem": auth.problem}
    token = parse_object(auth.body).get("token")
    accepted_token = (auth.status == 200 and not auth.problem and isinstance(token, str)
                      and re.fullmatch(r"[A-Za-z0-9_.+/=\-]+", token))
    subjects = {kind: {"digest": image[kind], "signature_discovery": "inconclusive"} for kind in ("index", "manifest")}
    report = {"repository": repo, "anonymous_token_exchange": auth_receipt, "subjects": subjects}
    if not accepted_token:
        for record in subjects.values():
            record["reason"] = "anonymous_token_unavailable"
        return report
    tokens.add(token)
    anchors, verified = check_locked_subjects(prefix, image, token, send, sleep)
    for kind, record in subjects.items():
        digest = record["digest"]
        record["subject"] = anchors[kind]
        record["subject_verified"] = verified[kind]
        if not verified[kind]:
            record["reason"] = "locked_subject_unverified"
            continue
        observations, rows, complete = discover_referrers(prefix, digest, token, send, sleep)
        record.update(referrer_requests=observations, referrers=rows, referrer_listing_complete=complete)
        path = f"{prefix}/manifests/{digest.replace(':', '-')}.sig"
        legacy, legacy_obs = get(path, token, send, sleep)
        record["legacy_signature_tag"] = legacy_obs
        found_candidate = bool(manifest(legacy, MEDIA_TYPES))
        known, remaining = [], []
        for row in rows or []:
            if kind == "manifest" and row["digest"] == provenance["attachment_manifest"]:
                details = known_provenance(prefix, row, provenance, digest, anchors[kind]["body_bytes"], token, send, sleep)
                known.append(details)
                if details["matched_known_provenance"]:
                    continue
            remaining.append(row)
        record.update(legacy_manifest_observed=found_candidate, known_provenance=known, unresolved_referrers=remaining)
        if found_candidate or remaining:
            record["signature_discovery"] = "candidate_or_unresolved_attachment"
        elif complete and missing_manifest(legacy):
            record["signature_discovery"] = "none_observed_in_checked_locations"
    return report


def verify(root, send=download, sleep=time.sleep):
    records = {}
    for name, expected in LOCKS.items():
        body = (root / "config" / name).read_bytes()
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError(f"Unexpected locked input {name}")
        records[name] = json.loads(body)
    images, inventory = records.values()
    tokens = set()
    report = {
        "registry": ORIGIN,
        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "lock_sha256": LOCKS,
        "images": {name: scan_image(image, inventory["provenance"][name], send, sleep, tokens)
                   for name, image in images["images"].items()},
        "publisher_signature_verified": False,
    }
    if tokens:
        pattern = re.compile("|".join(map(re.escape, sorted(tokens, key=len, reverse=True))))
        return omit_tokens(report, pattern)
    return report


if __name__ == "__main__":
    try:
        print(json.dumps(verify(Path(__file__).resolve().parents[2]), indent=2))
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
