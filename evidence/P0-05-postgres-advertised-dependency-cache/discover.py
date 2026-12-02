"""Find exact cached direct dependencies of the advertised PostgreSQL recipes."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess


COORDINATES = "39b353b36df4e7502284d19ef2c79dccdf5679457018efc609e7615fdd7fc26e"
RESPONSE_READER = "504bcac13db288755021b4347039561b51c2e0d899f6f475f1c835dde10687bd"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def response_reader(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == RESPONSE_READER, "Reviewed response reader differs")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def targets(report, path_pattern):
    owners = report["owners"]
    missing = report["missing_direct_dependencies"]
    require(report["combined_recipe_count"] == 5964 and report["owner_count"] == report["active_owner_count"] == len(owners) == 41
            and report["present_uninspected_direct_dependencies"] == [] and len(missing) == 126,
            "Reviewed unresolved direct dependency scope differs")
    groups = defaultdict(list)
    outputs = set()
    dependencies_by_recipe = {}
    for identifier, row in sorted(owners.items()):
        output = row["store_path"]
        recipe = row["advertised_recipe"]
        paths = row["uninspected_direct_dependencies"]
        require(row["id"] == identifier and path_pattern.fullmatch(output) and output not in outputs
                and path_pattern.fullmatch(recipe) and recipe.endswith(".drv") and row["registered_deriver"] is None
                and row["active_profile"] is True and row["candidate_source_state"] == "declared_sources_unresolved"
                and isinstance(paths, list) and paths and paths == sorted(set(paths)), "Unresolved candidate owner differs")
        outputs.add(output)
        require(dependencies_by_recipe.setdefault(recipe, paths) == paths, "Shared recipe has conflicting missing dependencies")
        for path in paths:
            require(path_pattern.fullmatch(path) and path.endswith(".drv"), "Invalid direct dependency store path")
            groups[path].append({"owner_id": identifier, "store_path": output, "advertised_recipe": recipe})
    require(missing == sorted(groups) and len({path_pattern.fullmatch(path)[1] for path in groups}) == 126
            and len(dependencies_by_recipe) == 40 and not dependencies_by_recipe.keys() & groups.keys()
            and sum(map(len, groups.values())) == 243,
            "Missing direct dependency inventory differs")
    return {path: groups[path] for path in sorted(groups)}


def collect(evidence):
    reader = response_reader(evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py")
    cache = reader["reviewed_cache"](evidence / "P0-05-postgres-cached-recipes" / "verify.py")
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", reader["TRANSPORT"])
    report = evidence / "P0-05-postgres-advertised-source-coordinates" / "verification.json"
    groups = targets(cache["decode_receipt"](reader["pinned_file"](report, COORDINATES)), transport["STORE_PATH"])
    origins = transport["ORIGINS"]
    version = transport["curl_version"]()
    controls = [(origin, path) for origin, (_, path) in origins.items()]
    schedule = controls + [(origin, path) for origin in origins for path in groups]
    with ThreadPoolExecutor(max_workers=4) as workers:
        rows = list(workers.map(lambda request: transport["probe"](*request), schedule))
    require(len(rows) == len(schedule), "Incomplete direct dependency lookup inventory")
    for request, row in zip(schedule, rows):
        reader["observe_descriptor"](row, request, None, cache, transport)
    observations = rows[len(controls):]
    return {"source_coordinate_report_sha256": COORDINATES, "curl_version": version, "dependency_count": len(groups),
            "candidate_owners_by_dependency": groups, "positive_controls": rows[:len(controls)], "observations": observations,
            "state_counts": {origin: dict(Counter(row["state"] for row in observations if row["origin"] == origin))
                             for origin in origins}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(json.dumps(collect(Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
