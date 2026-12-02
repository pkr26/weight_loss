"""Look up exact recipe hints from the retained PostgreSQL output cache observations."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess


SIGNED_OUTPUTS = "5fc7f067962f746feaad317c1a3121205b60aa46d1d65fbd5ad93478f90931f1"
SURVEY = "504bcac13db288755021b4347039561b51c2e0d899f6f475f1c835dde10687bd"
PRIMARY_SIGNER = {"nixos": "cache.nixos.org-1", "supabase": "nix-postgres-artifacts"}
CONTROL_REGISTRY = {"nixos": None, "supabase": True}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed_reader(path):
    source = path.read_bytes()
    require(sha256(source).hexdigest() == SURVEY, "Changed reviewed output cache reader")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), module)
    return module


def targets(report, transport):
    paths = transport["STORE_PATH"]
    controls = {(origin, path) for origin, (_, path) in transport["ORIGINS"].items()}
    grouped = defaultdict(lambda: defaultdict(list))
    selected = report["descriptors"]
    require(len(selected) == 130 and sum(row["positive_control"] is True for row in selected) == 2,
            "Output descriptor scope differs")
    observed = set()
    for row in selected:
        origin, output = row["origin"], row["store_path"]
        key = (origin, output)
        signatures = row["verified_signatures"]
        require(key not in observed and row["id"] == f"{origin}:{output}"
                and origin in transport["ORIGINS"] and paths.fullmatch(output)
                and row["positive_control"] is (key in controls)
                and PRIMARY_SIGNER[origin] in signatures and signatures.keys() <= set(PRIMARY_SIGNER.values())
                and row["signers"] == sorted(signatures) and all(flag is True for flag in signatures.values()),
                "Unexpected output descriptor or signer")
        observed.add(key)
        if row["positive_control"]:
            require(row["image_registry_matches"] is CONTROL_REGISTRY[origin], "Output descriptor control scope differs")
            continue
        require(row["image_registry_matches"] is True, "Output descriptor does not bind the image registry")
        hint = row["published_deriver_hint"]
        if hint is not None:
            require(paths.fullmatch(hint) and hint.endswith(".drv"), "Unsupported advertised recipe path")
            grouped[hint][output].append(origin)
    outputs = [output for by_output in grouped.values() for output in by_output]
    records = sum(len(origins) for by_output in grouped.values() for origins in by_output.values())
    require(controls <= observed and len(grouped) == len({paths.fullmatch(path)[1] for path in grouped}) == 61
            and len(outputs) == len(set(outputs)) == 62 and records == 65,
            "Advertised recipe inventory differs")
    return {path: {output: sorted(origins) for output, origins in sorted(owners.items())}
            for path, owners in sorted(grouped.items())}


def collect(evidence):
    reader = reviewed_reader(evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py")
    cache = reader["reviewed_cache"](evidence / "P0-05-postgres-cached-recipes" / "verify.py")
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", reader["TRANSPORT"])
    path = evidence / "P0-05-postgres-output-cache-signatures" / "verification.json"
    groups = targets(cache["decode_receipt"](reader["pinned_file"](path, SIGNED_OUTPUTS)), transport)
    origins = transport["ORIGINS"]
    version = transport["curl_version"]()
    controls = [(origin, positive) for origin, (_, positive) in origins.items()]
    schedule = controls + [(origin, recipe) for origin in origins for recipe in groups]
    with ThreadPoolExecutor(max_workers=4) as workers:
        rows = list(workers.map(lambda request: transport["probe"](*request), schedule))
    require(len(rows) == len(schedule), "Incomplete recipe descriptor inventory")
    for request, row in zip(schedule, rows):
        reader["observe_descriptor"](row, request, None, cache, transport)
    observations = rows[len(controls):]
    return {"output_fingerprint_report_sha256": SIGNED_OUTPUTS, "curl_version": version, "recipe_count": len(groups),
            "outputs_by_advertised_recipe": groups, "positive_controls": rows[:len(controls)], "observations": observations,
            "state_counts": {origin: dict(Counter(row["state"] for row in observations if row["origin"] == origin))
                             for origin in origins}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        report = collect(Path(__file__).resolve().parents[1])
        print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
