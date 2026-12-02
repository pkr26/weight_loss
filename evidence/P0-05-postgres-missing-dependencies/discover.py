"""Look up the exact missing PostgreSQL build dependency recipes."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess


COORDINATES = "9e8ded0328acdb3b4dfbea22a4987c6139ae0d55308c9f67b676c8e5df444a1a"
TRANSPORT = "af8a449c4ad586b3b9148894c97ec9e3df0a7aae8aead56aaca7e14f89e2a271"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed_transport(evidence):
    source = evidence / "P0-05-postgres-missing-derivations" / "discover.py"
    content = source.read_bytes()
    require(sha256(content).hexdigest() == TRANSPORT, "Changed reviewed Nix cache transport")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(source)}
    exec(compile(content, str(source), "exec"), module)
    return module


def dependency_paths(report, store_path):
    def valid_path(path):
        return isinstance(path, str) and path.endswith(".drv") and store_path.fullmatch(path) is not None

    require(isinstance(report, dict), "Missing dependency inventory is not an object")
    paths = report.get("missing_dependency_paths")
    owners = report.get("owners")
    require(isinstance(owners, dict) and len(owners) == 38 and type(report.get("owner_count")) is int
            and report["owner_count"] == 38 and report.get("present_uninspected_dependency_paths") == [],
            "Missing dependency owner scope differs")
    covered = set()
    for row in owners.values():
        dependencies = row.get("uninspected_dependencies") if isinstance(row, dict) else None
        require(isinstance(dependencies, list) and dependencies and all(map(valid_path, dependencies))
                and dependencies == sorted(set(dependencies)), "Invalid owner dependency list")
        covered.update(dependencies)
    require(isinstance(paths, list) and len(paths) == 52 and all(map(valid_path, paths))
            and paths == sorted(set(paths)) and set(paths) == covered
            and len({store_path.fullmatch(path)[1] for path in paths}) == 52,
            "Missing dependency scope differs")
    return paths


def survey(evidence):
    transport = reviewed_transport(evidence)
    previous = evidence / "P0-05-postgres-cached-source-coordinates" / "verification.json"
    raw = previous.read_bytes()
    require(sha256(raw).hexdigest() == COORDINATES, "Changed reviewed missing dependency inventory")
    paths = dependency_paths(json.loads(raw), transport["STORE_PATH"])
    destinations = transport["ORIGINS"]
    version = transport["curl_version"]()
    controls = [(origin, path) for origin, (_, path) in destinations.items()]
    requests = [(origin, path) for origin in destinations for path in paths]
    with ThreadPoolExecutor(max_workers=4) as workers:
        responses = list(workers.map(lambda item: transport["probe"](*item), controls + requests))
    observations = responses[len(controls):]
    return {"recovered_coordinates_sha256": COORDINATES, "curl_version": version, "dependency_count": len(paths),
            "positive_controls": responses[:len(controls)], "observations": observations,
            "state_counts": {origin: dict(Counter(row["state"] for row in observations if row["origin"] == origin)) for origin in destinations}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(json.dumps(survey(Path(__file__).resolve().parents[1]), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
