"""Trace exact NSS certificate source candidate declarations and cache observations."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import tarfile


CACHE = "2db506876ce91c056b32c8cc5a64fd34fb31dd0041f692a6cb0547498ceb222b"
CLOSED = "1313f886ae680fa17ab791f1904e599eaf892dc50af638b75a6d9644854a6496"
SOURCE_GRAPH = "d7f06a35daae4ea5520af2a25d3cf8da86e09bb4f1f8309f344aa179a02ce369"
RESPONSE = "504bcac13db288755021b4347039561b51c2e0d899f6f475f1c835dde10687bd"
RETAINED_CACHE_REPORTS = {
    "P0-05-postgres-cached-recipes": "dd1c43aa7c04d78dc7e84ff7f1a2d207f7aecd740d77d73a1c23fb4d57d5f77d",
    "P0-05-postgres-cached-dependencies": "e4d704f9b0315e1a308a4a7390e3920bdbd0e015e7c376ad5edee468a30745c0",
}
OWNER_ID = "54bbf5e1b026e34e"
STORE_PREFIX = "/nix/store/"
OWNER_PATH = STORE_PREFIX + "2g4zfwsrkydpisqk3lz42cf9ak2lfvnc-nss-cacert-3.117"
OWNER_RECIPE = STORE_PREFIX + "2msp1s70fwwqa0f4yll2hkvsc2pvjjwv-nss-cacert-3.117.drv"
OWNER_OUTPUTS = {
    "hashed": [STORE_PREFIX + "d9s4asmyvjwn24d8pv304y6acv8ny8jk-nss-cacert-3.117-hashed", "", ""],
    "out": [OWNER_PATH, "", ""],
    "p11kit": [STORE_PREFIX + "l28nmvjzb5kdxplwlc8r1p25xb201c91-nss-cacert-3.117-p11kit", "", ""],
    "unbundled": [STORE_PREFIX + "176yb2pa10ff5dskgb8rj8pjz8ys0srw-nss-cacert-3.117-unbundled", "", ""],
}
CERTDATA_PATH = STORE_PREFIX + "474wql030ic28yyj0srcrlvriym55yii-nss-cacert-certdata-3.117"
CERTDATA_RECIPE = STORE_PREFIX + "sjn3zxwidnyi6swr9gsp0shjjsgsh0h6-nss-cacert-certdata-3.117.drv"
SOURCE_RECIPE = STORE_PREFIX + "0vwj6hn3qwa12bf0is45n60dr46rqmz7-source.drv"
SOURCE_PATH = STORE_PREFIX + "6f5hzr8ripy2zf6vq6vxmhr8648bc28v-source"
CERTDATA_FILE = "lib/ckfw/builtins/certdata.txt"
INSTALL = f"runHook preInstall\n\nmkdir $out\ncp {CERTDATA_FILE} $out\n\nrunHook postInstall\n"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cache_reader(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == CACHE, "Reviewed NSS cache reader differs")
    module = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), module)
    return module


def trace(owner, registry, paths, selected, direct, coord, reader):
    require(owner["id"] == OWNER_ID and owner["name"] == "nss-cacert" and owner["version"] == "3.117"
            and owner["store_path"] == OWNER_PATH and owner["advertised_recipe"] == OWNER_RECIPE
            and owner["active_profile"] is True and owner["registered_deriver"] is None
            and owner["output_declaration"] == {"name": "out", "hash_algorithm": "", "hash": ""}
            and owner["candidate_source_state"] == "declared_sources_unresolved"
            and owner["uninspected_direct_dependencies"] == [] and len(owner["candidate_sources"]) == 1,
            "NSS candidate owner scope differs")
    source = owner["candidate_sources"][0]
    require(source["path"] == CERTDATA_PATH and source["deriver"] == CERTDATA_RECIPE and source["output"] == "out"
            and source["state"] == "no_supported_fixed_hash" and source["present_in_copy_layer"] is False
            and source["platform"] == "aarch64-linux"
            and registry[OWNER_PATH][0] == owner["registered_nar_hash"] and registry[OWNER_PATH][2] is None
            and OWNER_PATH in paths and not ({OWNER_RECIPE, CERTDATA_PATH, CERTDATA_RECIPE, SOURCE_PATH, SOURCE_RECIPE} & paths),
            "NSS registered or extraction identity differs")
    owner_raw = selected[OWNER_RECIPE]
    extraction_raw = direct[CERTDATA_RECIPE]
    parent, parent_deps, parent_env, parent_platform = coord["parse_recipe"](owner_raw, reader)
    extracted, extracted_deps, extracted_env, extracted_platform = coord["parse_recipe"](extraction_raw, reader)
    parent_attrs = coord["attributes"](parent_env)
    extraction_attrs = coord["attributes"](extracted_env)
    require(sha256(owner_raw).hexdigest() == owner["advertised_recipe_sha256"] and parent_platform == "aarch64-linux"
            and parent == OWNER_OUTPUTS and parent_deps[CERTDATA_RECIPE] == ["out"]
            and parent_attrs["out"] == OWNER_PATH and parent_attrs["src"] == CERTDATA_PATH
            and sha256(extraction_raw).hexdigest() == source["deriver_sha256"] and extracted_platform == "aarch64-linux"
            and extracted == {"out": [CERTDATA_PATH, "", ""]} and extracted_deps[SOURCE_RECIPE] == ["out"]
            and extraction_attrs["out"] == CERTDATA_PATH and extraction_attrs["src"] == SOURCE_PATH
            and extraction_attrs["installPhase"] == INSTALL and extraction_attrs["patches"] == "",
            "NSS certificate source declarations differ")
    return {"candidate_owner": owner, "candidate_owner_output_paths": {label: values[0] for label, values in sorted(parent.items())},
            "certificate_relative_path": CERTDATA_FILE,
            "certificate_extraction_phase_sha256": sha256(INSTALL.encode("ascii")).hexdigest(),
            "source_input_recipe": SOURCE_RECIPE, "source_input_label": "out", "declared_source_path": SOURCE_PATH,
            "original_image_has_source_recipe": False, "original_image_has_source_path": False}


def probe(request, response, cache, transport):
    row = transport["probe"](*request)
    validated = response["observe_descriptor"](row, request, None, cache, transport)
    return row if request[1] == SOURCE_RECIPE else validated


def discover(archive, evidence):
    cache = cache_reader(evidence / "P0-05-postgres-cached-recipes" / "verify.py")
    closed = cache["load_reviewed"](evidence / "P0-05-postgres-advertised-resolved-sources" / "verify.py", CLOSED)
    candidate = closed["coordinate_verifier"](evidence / "P0-05-postgres-advertised-source-coordinates" / "verify.py")
    response = cache["load_reviewed"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py", RESPONSE)
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    image = cache["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    binding = image["locked_json"](evidence / "P0-05-postgres-nix-closure" / "binding.json", image["BINDING"])
    registry, _, paths = coord["read_image"](archive, binding, image)
    graph = image["locked_json"](evidence / "P0-05-postgres-advertised-resolved-sources" / "verification.json", SOURCE_GRAPH)
    selected, _ = candidate["advertised_recipes"](evidence, cache, transport, coord, reader, image)
    direct, _ = closed["direct_recipes"](evidence, cache, coord, image, reader, transport)
    observed = trace(graph["owners"][OWNER_ID], registry, paths, selected, direct, coord, reader)
    cached = set(selected) | direct.keys()
    for package, digest in RETAINED_CACHE_REPORTS.items():
        cached.update(image["locked_json"](evidence / package / "verification.json", digest)["recipes"])
    require(len(cached) == 243, "Retained cached recipe scope differs")
    observed["source_input_recipe_in_retained_cached_cohorts"] = SOURCE_RECIPE in cached
    tool_version = transport["curl_version"]()
    controls = [(origin, path) for origin, (_, path) in transport["ORIGINS"].items()]
    requests = [(origin, path) for origin in transport["ORIGINS"] for path in (SOURCE_RECIPE, SOURCE_PATH)]
    observations = [probe(request, response, cache, transport) for request in controls + requests]
    return {"source_graph_sha256": SOURCE_GRAPH, "image_sha256": image["ARCHIVE_HASH"], "curl_version": tool_version,
            "trace": observed, "positive_controls": observations[:len(controls)], "observations": observations[len(controls):]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(discover(args.image, Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, sqlite3.Error, tarfile.TarError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
