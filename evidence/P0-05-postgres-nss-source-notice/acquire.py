"""Acquire the exact upstream archive named by the authenticated NSS recipe."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile


SOURCE_REPORT = "8b3d1d26abf81e3ce388c179aea03daeeec968ef328b21b7798224d60a6c6d69"
TRACE_REPORT = "4e82ad29cc85333df6c56e93d5ddd4bc11026c8db55e9ec08fc657eff5e5bd3a"
RECURSIVE_ACQUIRE = "f00ec4f3622548e50f96129de81ab0573b2d4c4d6348f6d555ae2bc6d71839e2"
ROOT_STRIP = "757b457002f681dd7f97ad0223ec904cf736cd669699f746ba5440d5e4796459"
MAX_REPORT = 32 * 1024
SOURCE_RECIPE = "/nix/store/0vwj6hn3qwa12bf0is45n60dr46rqmz7-source.drv"
SOURCE_PATH = "/nix/store/6f5hzr8ripy2zf6vq6vxmhr8648bc28v-source"
SOURCE_SHA256 = "b00b344e25774cafd6b601ef12397628502079bc9665899c45c9b18e99f600c1"
SOURCE_NAR_BYTES = 190466784
CERTDATA = "lib/ckfw/builtins/certdata.txt"
NSS_ARCHIVE = "https://github.com/nss-dev/nss/archive/NSS_3_117_RTM.tar.gz"
NSS_CANONICAL_ARCHIVE = "https://github.com/mozilla/nss/archive/NSS_3_117_RTM.tar.gz"
NSS_CODELOAD_ARCHIVE = "https://codeload.github.com/mozilla/nss/tar.gz/refs/tags/NSS_3_117_RTM"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_report(path, digest):
    with path.open("rb") as source:
        raw = source.read(MAX_REPORT + 1)
    require(len(raw) <= MAX_REPORT and sha256(raw).hexdigest() == digest, "Reviewed NSS evidence report differs")
    return json.loads(raw)


def acquisition_reader(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == RECURSIVE_ACQUIRE, "Reviewed recursive acquisition tool differs")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), module)
    return module


def target(evidence):
    saved = read_report(evidence / "P0-05-postgres-nss-source-recipe" / "verification.json", SOURCE_REPORT)
    trace = read_report(evidence / "P0-05-postgres-nss-source-trace" / "observations.json", TRACE_REPORT)["trace"]
    output, coordinates = saved["source_descriptor"], saved["coordinates"]["fixed_source"]
    require(saved["trace_sha256"] == TRACE_REPORT and saved["verified_signer"] == "cache.nixos.org-1"
            and saved["recipe_descriptor"]["store_path"] == trace["source_input_recipe"] == SOURCE_RECIPE
            and output["store_path"] == trace["declared_source_path"] == SOURCE_PATH
            and output["nar_sha256"] == coordinates["sha256"] == SOURCE_SHA256
            and type(output["nar_size"]) is int and output["nar_size"] == SOURCE_NAR_BYTES and output["references"] == []
            and coordinates["state"] == "fixed_source_coordinates" and coordinates["hash_mode"] == "recursive"
            and coordinates["revision"] == "NSS_3_117_RTM" and coordinates["urls"] == [NSS_ARCHIVE]
            and coordinates["post_fetch_sha256"] == ROOT_STRIP and trace["certificate_relative_path"] == CERTDATA
            and trace["candidate_owner"]["registered_deriver"] is None and trace["candidate_owner"]["active_profile"] is True,
            "Reviewed NSS source tree, recipe or candidate scope differs")
    return {"source": {"sha256": SOURCE_SHA256, "urls": [NSS_ARCHIVE], "deriver": SOURCE_RECIPE},
            "candidate_owner": trace["candidate_owner"], "signed_source_descriptor": output}


def download_canonical(archives, recursive, transport):
    receipt = {"url": NSS_CANONICAL_ARCHIVE, "observed_at_utc": datetime.now(timezone.utc).isoformat(),
               "store_path": SOURCE_PATH, "deriver": SOURCE_RECIPE, "nar_sha256": SOURCE_SHA256}
    redirects = []
    expected = NSS_CANONICAL_ARCHIVE
    with tempfile.TemporaryDirectory(dir=archives) as temporary:
        body = Path(temporary) / "archive"
        try:
            result = transport["request"](expected, body)
            status, size, effective, location = transport["transfer_fields"](result.stdout)
            if (result.returncode == 0 and effective == expected and status in recursive["REDIRECT_STATUSES"]
                    and location == NSS_CODELOAD_ARCHIVE):
                redirects.append({"kind": "source_archive", "http_status": status})
                expected = NSS_CODELOAD_ARCHIVE
                body = Path(temporary) / "codeload"
                result = transport["request"](expected, body)
                status, size, effective, _ = transport["transfer_fields"](result.stdout)
        except (OSError, subprocess.TimeoutExpired) as error:
            return {**receipt, "curl_exit": None, "http_status": None, "transfer_bytes": None, "remote_host": None,
                    "effective_url": None, "redirects": redirects, "state": "transfer_unconfirmed",
                    "transport_error": "process_timeout" if isinstance(error, subprocess.TimeoutExpired) else "launch_failed"}
        host = transport["https_host"](effective) if effective is not None else None
        receipt.update({"curl_exit": result.returncode, "http_status": status, "transfer_bytes": size, "remote_host": host,
                        "effective_url": effective if effective == expected else None, "redirects": redirects})
        if (result.returncode != 0 or status != 200 or effective != expected or not size
                or size > transport["MAX_SOURCE"] or not body.is_file()):
            return {**receipt, "state": "transfer_unconfirmed"}
        with body.open("rb") as stream:
            if os.fstat(stream.fileno()).st_size != size:
                return {**receipt, "state": "transfer_unconfirmed"}
            digest = transport["bounded_digest"](stream, size)
        if digest is None:
            return {**receipt, "state": "transfer_unconfirmed"}
        os.link(body, archives / SOURCE_PATH.rsplit("/", 1)[1].split("-", 1)[0])
    return {**receipt, "state": "archive_observed", "body_bytes": size, "body_sha256": digest}


def acquire(archives, recursive, transport):
    initial = {"url": NSS_ARCHIVE, "observed_at_utc": datetime.now(timezone.utc).isoformat()}
    with tempfile.TemporaryDirectory(dir=archives) as temporary:
        try:
            result = transport["request"](NSS_ARCHIVE, Path(temporary) / "original-response")
        except (OSError, subprocess.TimeoutExpired) as error:
            return {**initial, "curl_exit": None, "http_status": None, "transfer_bytes": None, "remote_host": None,
                    "transport_error": "process_timeout" if isinstance(error, subprocess.TimeoutExpired) else "launch_failed",
                    "state": "transfer_unconfirmed"}, None
        status, size, effective, location = transport["transfer_fields"](result.stdout)
    host = transport["https_host"](effective) if effective is not None else None
    initial.update({"curl_exit": result.returncode, "http_status": status, "transfer_bytes": size, "remote_host": host})
    if result.returncode != 0 or status != 301 or effective != NSS_ARCHIVE or location != NSS_CANONICAL_ARCHIVE:
        return {**initial, "state": "transfer_unconfirmed"}, None
    initial.update({"recognized_destination": NSS_CANONICAL_ARCHIVE, "state": "repository_transfer_observed"})
    return initial, download_canonical(archives, recursive, transport)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives", type=Path, required=True)
    args = parser.parse_args()
    evidence = Path(__file__).resolve().parents[1]
    try:
        target(evidence)
        acquisition = acquisition_reader(evidence / "P0-05-postgres-advertised-recursive-notices" / "acquire.py")
        transport = acquisition["load_reviewed"](evidence / "P0-05-postgres-advertised-flat-notices" / "acquire.py", acquisition["FLAT_ACQUISITION"])
        version = transport["curl_version"]()
        args.archives.mkdir(mode=0o700)
        initial, received = acquire(args.archives, acquisition, transport)
        print(json.dumps({"source_recipe_report_sha256": SOURCE_REPORT, "curl_version": version, "original_request": initial,
                          "canonical_wrapper_request": received},
                         indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, RecursionError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    if received is None or received["state"] != "archive_observed":
        parser.exit(2, "The NSS upstream archive remains unobserved\n")


if __name__ == "__main__":
    main()
