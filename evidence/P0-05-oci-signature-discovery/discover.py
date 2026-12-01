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
MEDIA_TYPES = {INDEX, MANIFEST, "application/vnd.docker.distribution.manifest.list.v2+json",
               "application/vnd.docker.distribution.manifest.v2+json"}
MAX_BODY = 1024 * 1024
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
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


def download(path, headers):
    request = Request(ORIGIN + path, headers=headers, method="GET")
    try:
        try:
            response = OPENER.open(request, timeout=20)
        except HTTPError as error:
            response = error
        with response:
            body = response.read(MAX_BODY + 1)
            if len(body) > MAX_BODY:
                return Reply(response.code, {}, b"", "response_too_large")
            single_headers = ("content-type", "docker-content-digest", "retry-after")
            if any(len(response.headers.get_all(name, [])) > 1 for name in single_headers):
                return Reply(response.code, {}, b"", "ambiguous_response_headers")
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

    try:
        result = json.loads(body, object_pairs_hook=unique_keys)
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
    if result.get("schemaVersion") != 2 or result.get("mediaType", content_type) != content_type:
        return {}
    calculated = "sha256:" + hashlib.sha256(response.body).hexdigest()
    if response.headers.get("docker-content-digest", calculated) != calculated or (digest and digest != calculated):
        return {}
    return result


def descriptors(index):
    items = index.get("manifests")
    if not isinstance(items, list):
        return None
    rows = []
    for item in items:
        if (not isinstance(item, dict) or not isinstance(item.get("digest"), str) or not DIGEST.fullmatch(item["digest"])
                or type(item.get("size")) is not int or item["size"] <= 0
                or not isinstance(item.get("mediaType"), str) or item["mediaType"] not in MEDIA_TYPES
                or not isinstance(item.get("artifactType", ""), str)):
            return None
        rows.append({key: item[key] for key in ("digest", "size", "mediaType", "artifactType") if key in item})
    return rows if len({item["digest"] for item in rows}) == len(rows) else None


def missing_manifest(response):
    failures = parse_object(response.body).get("errors")
    return (response.status == 404 and not response.problem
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
             and isinstance(subject, dict) and subject.get("digest") == locked_manifest
             and subject.get("size") == subject_size and subject.get("mediaType") == MANIFEST
             and isinstance(layers, list) and len(layers) == 1 and isinstance(layers[0], dict))
    if valid:
        layer = layers[0]
        annotations = layer.get("annotations")
        valid = (layer.get("digest") == expected["statement"] and layer.get("mediaType") == "application/vnd.in-toto+json"
                 and isinstance(annotations, dict) and annotations.get("in-toto.io/predicate-type") == "https://slsa.dev/provenance/v1")
    return {"request": evidence, "expected_provenance_layer": expected["statement"], "matched_known_provenance": valid}


def scan_image(image, provenance, send, sleep):
    repo = image["repository"]
    prefix = f"/v2/{repo}"
    query = urlencode({"service": "public.ecr.aws", "scope": f"repository:{repo}:pull"})
    auth, attempts = fetch("/token/?" + query, None, send, sleep)
    auth_receipt = {"status": auth.status, "attempt_statuses": attempts, "problem": auth.problem}
    token = parse_object(auth.body).get("token")
    subjects = {}
    for kind, media in (("index", INDEX), ("manifest", MANIFEST)):
        digest = image[kind]
        record = {"digest": digest, "signature_discovery": "inconclusive"}
        subjects[kind] = record
        if (auth.status != 200 or auth.problem or not isinstance(token, str)
                or not re.fullmatch(r"[A-Za-z0-9_.+/=\-]+", token)):
            record["reason"] = "anonymous_token_unavailable"
            continue
        reply, evidence = get(f"{prefix}/manifests/{digest}", token, send, sleep)
        value = manifest(reply, {media}, digest)
        if kind == "index":
            items = value.get("manifests")
            matches = [item for item in items if isinstance(item, dict) and item.get("digest") == image["manifest"]
                       and isinstance(item.get("platform"), dict) and item["platform"].get("os") == "linux"
                       and item["platform"].get("architecture") == "arm64"] if isinstance(items, list) else []
            anchor_verified = len(matches) == 1
        else:
            config = value.get("config")
            anchor_verified = isinstance(config, dict) and config.get("digest") == image["config"]
        record["subject"] = evidence
        record["subject_verified"] = anchor_verified
        if not anchor_verified:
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
                details = known_provenance(prefix, row, provenance, digest, len(reply.body), token, send, sleep)
                known.append(details)
                if details["matched_known_provenance"]:
                    continue
            remaining.append(row)
        record.update(legacy_manifest_observed=found_candidate, known_provenance=known, unresolved_referrers=remaining)
        if found_candidate or remaining:
            record["signature_discovery"] = "candidate_or_unresolved_attachment"
        elif complete and missing_manifest(legacy):
            record["signature_discovery"] = "none_observed_in_checked_locations"
    return {"repository": repo, "anonymous_token_exchange": auth_receipt, "subjects": subjects}


def verify(root, send=download, sleep=time.sleep):
    records = {}
    for name, expected in LOCKS.items():
        body = (root / "config" / name).read_bytes()
        if hashlib.sha256(body).hexdigest() != expected:
            raise ValueError(f"Unexpected locked input {name}")
        records[name] = json.loads(body)
    images, inventory = records.values()
    return {
        "registry": ORIGIN,
        "observed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "lock_sha256": LOCKS,
        "images": {name: scan_image(image, inventory["provenance"][name], send, sleep)
                   for name, image in images["images"].items()},
        "publisher_signature_verified": False,
    }


if __name__ == "__main__":
    try:
        print(json.dumps(verify(Path(__file__).resolve().parents[2]), indent=2))
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
