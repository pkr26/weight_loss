"""Trace source inputs for four newly observed PostgreSQL owner declarations."""

import argparse
from base64 import b64decode
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import lzma
from pathlib import Path
import re
import sqlite3
import subprocess
import tarfile
import zlib


OWNER_TOOL = "e9c21d24bc343dbe8ae0551048197c8f308d5476f42ab94841bebee7cf66ebd2"
OWNER_REPORT = "25cd22fcda09c901c8584a11d94fd4e9368d9341df9033e555118d8a9a890670"
RESPONSE_TOOL = "504bcac13db288755021b4347039561b51c2e0d899f6f475f1c835dde10687bd"
CACHE_REPORTS = {
    "P0-05-postgres-cached-recipes": "dd1c43aa7c04d78dc7e84ff7f1a2d207f7aecd740d77d73a1c23fb4d57d5f77d",
    "P0-05-postgres-cached-dependencies": "e4d704f9b0315e1a308a4a7390e3920bdbd0e015e7c376ad5edee468a30745c0",
}
STORE = "/nix/store/"
# The input label and src path are checked against the retained parent recipe.
INPUTS = {
    "62fed51f6e127fdc": ("sw8giwsi2mamkzixwf959m4jcghfv3xb-source.drv", "nxyy87gihi51ji4xvrjkg9d57qnb7hnk-source"),
    "6debaed174a64cc3": ("ks6zn9xn6lddv1knhs3dziwqi2m28s6z-source.drv", "w0fyq7vdpja3yawg943an3zr644cqx1v-source"),
    "92cb55d5c28753a6": ("1hzjdr02jqmjkcg41i5mi3psr8104130-source.drv", "kqsf9w1ms8mwsw9lkfialmdnx97g2x6l-source"),
    "d957cefd2915936d": ("95x0rchnaydh7hgidhbvw2dfrhxh6265-keyutils-1.6.3.tar.gz.drv", "9n3d2g1pplp7bacghxkqb73z0fipgn2h-keyutils-1.6.3.tar.gz"),
}
MAX_RECEIPT = 512 * 1024
FLAT_ADDRESS = re.compile(rb"(?m)^CA: fixed:(sha256:[01][0-9abcdfghijklmnpqrsvwxyz]{51})\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def owner_tool(evidence):
    path = evidence / "P0-05-postgres-refreshed-owner-index" / "verify.py"
    code = path.read_bytes()
    require(sha256(code).hexdigest() == OWNER_TOOL, "Changed reviewed owner index verifier")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(code, str(path), "exec"), module)
    return module


def trace(index, scanner_owners, original_paths, cached_paths, recipes, recipe_rows, coord, reader):
    selected = {identifier: row for identifier, row in index["owners"].items()
                if row["state"] != row["previous_state"] and row["candidate_notice_link"] is None}
    require(selected.keys() == INPUTS.keys(), "New dependency owner inventory differs")
    result = {}
    for identifier, row in sorted(selected.items()):
        original = scanner_owners[identifier]
        require(row["id"] == identifier and row["active_profile"] is original["active_profile"] is True
                and row["deriver"] is original["deriver"] is None and row["registry_state"] == "no_registered_deriver"
                and row["registered_recipe_available"] is False
                and all(row[key] == original[key] for key in ("id", "name", "version", "store_path", "registered_nar_hash"))
                and row["previous_state"] == "no_matching_output_observed" and row["state"] == "one_matching_output_observed"
                and len(row["observed_outputs"]) == 1 and row["store_path"] in original_paths,
                "Selected dependency owner differs from locked registry")
        observed = row["observed_outputs"][0]
        parent, path = observed["deriver"], row["store_path"]
        raw, receipt = recipes[parent], recipe_rows[parent]
        outputs, deps, env, platform = coord["parse_recipe"](raw, reader)
        sha = sha256(raw).hexdigest()
        recipe, declared = (STORE + name for name in INPUTS[identifier])
        require(observed["evidence"] == "advertised_direct_dependency"
                and observed["platform"] == receipt["platform"] == platform == "aarch64-linux"
                and observed["deriver_sha256"] == receipt["recipe_sha256"] == sha
                and receipt["state"] == "recipe_verified" and type(receipt["recipe_bytes"]) is int and receipt["recipe_bytes"] == len(raw)
                and sorted(outputs) == receipt["output_names"]
                and [label for label, values in outputs.items() if values[0] == path] == [observed["output"]]
                and outputs[observed["output"]] == [path, "", ""]
                and observed["declared_output_hash_algorithm"] == observed["declared_output_hash"] == ""
                and coord["declared_paths"](coord["attributes"](env)) == [declared]
                and recipe in receipt["references"] and deps.get(recipe) == ["out"]
                and parent in cached_paths and parent not in original_paths
                and recipe not in original_paths and recipe not in cached_paths and declared not in original_paths,
                "Dependency output, authenticated source input or store scope differs")
        result[identifier] = {**{key: row[key] for key in ("id", "name", "version", "store_path", "active_profile", "registered_nar_hash")},
                              "registered_deriver": None, "candidate_recipe": parent, "candidate_recipe_sha256": sha,
                              "candidate_output": observed["output"], "source_input_recipe": recipe, "source_input_label": "out",
                              "declared_source_path": declared, "input_reference_state": "declared_input_output_unverified"}
    require(len({row["candidate_recipe"] for row in result.values()}) == len(result), "Dependency owner recipes overlap")
    return result


def fixed_path(path, address, cache):
    name = path.removeprefix(STORE).split("-", 1)[1]
    if address.startswith("fixed:r:"):
        digest = cache["hash_from_nix32"](address.removeprefix("fixed:r:")).hex()
        fingerprint = f"source:sha256:{digest}:/nix/store:{name}"
    else:
        digest = cache["hash_from_nix32"](address.removeprefix("fixed:")).hex()
        inner = sha256(f"fixed:out:sha256:{digest}:".encode("ascii")).hexdigest()
        fingerprint = f"output:out:sha256:{inner}:/nix/store:{name}"
    folded = bytearray(20)
    for index, value in enumerate(sha256(fingerprint.encode("ascii")).digest()):
        folded[index % len(folded)] ^= value
    return STORE + cache["nix32"](folded) + "-" + name


def flat_descriptor(row, path, response, cache, transport):
    # The older generic reader handles recursive and absent content addresses.
    # Validate every other descriptor field with that same reader.
    headers = row["headers"]
    if (not headers or not row.get("body_base64") or headers["content_type"] != "text/x-nix-narinfo"
            or not transport["supported_framing"](headers, row["curl_transfer_bytes"])):
        return None
    raw = b64decode(row["body_base64"], validate=True)
    address = FLAT_ADDRESS.search(raw)
    if address is None:
        return None
    fields = response["published_fields"](raw[:address.start()] + raw[address.end():], path, transport)
    content_address = "fixed:" + address[1].decode("ascii")
    if fields is None or fields["references"] or fields["content_address"] is not None or fixed_path(path, content_address, cache) != path:
        return None
    return {**fields, "content_address": content_address}


def observations(rows, schedule, roles, response, cache, transport):
    require(isinstance(rows, list) and len(rows) == len(schedule), "Cache response schedule differs")
    result = []
    for row, request in zip(rows, schedule):
        origin, path = request
        checked = response["observe_descriptor"](row, request, None, cache, transport)
        role = roles.get(path, "positive_control")
        state = checked["state"]
        descriptor = checked.get("published_descriptor")
        if role == "source_input_recipe" and state in {"descriptor_present", "descriptor_unrecognized"}:
            state, descriptor = "text_descriptor_unrecognized", None
            if origin == "nixos" and row["state"] == "descriptor_present":
                try:
                    descriptor = cache["decode_descriptor"](row, transport)
                except (ValueError, KeyError):
                    pass
                else:
                    state = "text_descriptor_unverified"
        elif role == "declared_source_path" and state == "descriptor_unrecognized":
            descriptor = flat_descriptor(row, path, response, cache, transport)
            if descriptor is not None:
                state = "flat_descriptor_unverified"
        elif role == "declared_source_path" and descriptor is not None:
            address = descriptor["content_address"]
            if address and fixed_path(path, address, cache) != path:
                state, descriptor = "descriptor_unrecognized", None
        result.append({"role": role, "state": state, "published_descriptor": descriptor, "response": row})
    return result


def collect(archive, evidence, receipt=None):
    tool = owner_tool(evidence)
    base = tool["reviewed"](evidence, "P0-05-postgres-unresolved-owner-index", tool["BASE_TOOL"])
    extension = tool["reviewed"](evidence, "P0-05-postgres-advertised-resolved-sources", tool["EXTENDED_TOOL"])
    owner = base["reviewed_reader"](evidence)["owner_reader"](evidence)
    cache = owner["read_reviewed"](evidence / "P0-05-postgres-cached-recipes" / "verify.py", owner["CACHED_TOOL"])
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    image = cache["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    response = cache["load_reviewed"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py", RESPONSE_TOOL)
    locked = image["locked_json"]
    closure = evidence / "P0-05-postgres-nix-closure"
    binding = locked(closure / "binding.json", image["BINDING"])
    index = locked(closure / "store-index.json", image["STORE_INDEX"])
    scanner = locked(evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", coord["SCANNER"])
    registry, _, original_paths = coord["read_image"](archive, binding, image)
    recipes, recipe_rows = extension["direct_recipes"](evidence, cache, coord, image, reader, transport)
    coordinate_dir = evidence / "P0-05-postgres-advertised-source-coordinates"
    candidate = extension["coordinate_verifier"](coordinate_dir / "verify.py")
    cached_groups = [set(recipes)]
    for component, digest in CACHE_REPORTS.items():
        cached_groups.append(set(locked(evidence / component / "verification.json", digest)["recipes"]))
    advertised = locked(evidence / "P0-05-postgres-advertised-recipe-bytes" / "verification.json", candidate["ADVERTISED_REPORT"])
    nss = locked(evidence / "P0-05-postgres-nss-source-recipe" / "verification.json", tool["NSS_REPORT"])
    cached_groups.extend([set(advertised["recipes"]), {nss["recipe_descriptor"]["store_path"]}])
    cached_paths = set.union(*cached_groups)
    require(len(cached_paths) == sum(map(len, cached_groups)) == 244 and not cached_paths & original_paths,
            "Authenticated recipe cohorts differ")
    owner_index = locked(evidence / "P0-05-postgres-refreshed-owner-index" / "verification.json", OWNER_REPORT)
    require(owner_index["image_sha256"] == image["ARCHIVE_HASH"], "Owner index image binding differs")
    owners = trace(owner_index, coord["owner_rows"](scanner, index, registry), original_paths, cached_paths, recipes, recipe_rows, coord, reader)
    roles = {row[key]: key for row in owners.values() for key in ("source_input_recipe", "declared_source_path")}
    controls = [(origin, path) for origin, (_, path) in transport["ORIGINS"].items()]
    hashes = {transport["STORE_PATH"].fullmatch(path)[1] for path in roles.keys() | {path for _, path in controls}}
    require(len(roles) == 8 and len(controls) == 2 and len(hashes) == 10, "Source path lookup inventory differs")
    schedule = controls + [(origin, path) for origin in transport["ORIGINS"] for path in sorted(roles)]

    if receipt is None:
        version = transport["curl_version"]()
        with ThreadPoolExecutor(max_workers=4) as workers:
            rows = list(workers.map(lambda request: transport["probe"](*request), schedule))
    else:
        with receipt.open("rb") as stream:
            raw = stream.read(MAX_RECEIPT + 1)
        require(len(raw) <= MAX_RECEIPT, "Oversized source cache receipt")
        prior = cache["decode_receipt"](raw)
        version = prior["curl_version"]
        rows = [item["response"] for item in prior["positive_controls"] + prior["observations"]]

    parsed_version = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
    require(parsed_version is not None and tuple(map(int, parsed_version.groups())) >= (8, 4, 0), "Source cache curl version differs")
    classified = observations(rows, schedule, roles, response, cache, transport)
    standard = classified[:len(controls)]
    findings = classified[len(controls):]
    report = {"owner_index_sha256": OWNER_REPORT, "image_sha256": image["ARCHIVE_HASH"], "curl_version": version,
              "owners": owners, "positive_controls": standard, "observations": findings,
              "positive_controls_passed": all(row["state"] == "descriptor_present" for row in standard),
              "counts": {origin: dict(Counter(row["state"] for row in findings if row["response"]["origin"] == origin))
                         for origin in transport["ORIGINS"]}}
    if receipt is not None:
        canonical = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")
        require(canonical == raw, "Replayed source cache observations differ from retained evidence")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--responses", type=Path, help="replay the archived survey with no network access")
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args.image, Path(__file__).resolve().parents[1], args.responses),
                         indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, AttributeError, RecursionError, sqlite3.Error, tarfile.TarError,
            lzma.LZMAError, zlib.error, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
