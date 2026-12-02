"""Authenticate the exact NSS source recipe and its separately signed output metadata."""

import argparse
from base64 import b64decode, b64encode
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import re
import subprocess
import tempfile


TRACE_TOOL = "8c5c9a5bfb4354a863773b697ea723959463c4d2fbdeac75045d7fee53858c38"
TRACE = "4e82ad29cc85333df6c56e93d5ddd4bc11026c8db55e9ec08fc657eff5e5bd3a"
RECIPE_TOOL = "073558dd89715da3b1e4f42800927ac3bfefd2a89e8f58be3e1e3d55babc1f7d"
MAX_RECEIPT = 32 * 1024
MAX_SOURCE_COMPRESSED = 128 * 1024 * 1024
MAX_SOURCE_NAR = 256 * 1024 * 1024
STORE = "/nix/store/"
ALTERNATE_SOURCE_RECIPE = STORE + "72pyn8synfqc7rk1hvpygwk4fdc691ab-source.drv"
NSS_REVISION = "NSS_3_117_RTM"
NSS_ARCHIVE = f"https://github.com/nss-dev/nss/archive/{NSS_REVISION}.tar.gz"
NSS_RECIPE_TEXT = "f0376bfa411ee4a56c0ee580c08f8eac330fe32c29792aec1ea41619fc5d731c"
ROOT_STRIP = "757b457002f681dd7f97ad0223ec904cf736cd669699f746ba5440d5e4796459"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def trace_reader(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == TRACE_TOOL, "Reviewed NSS trace reader differs")
    scope = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(raw, str(path), "exec"), scope)
    return scope


def fixed_source_path(digest, cache):
    raw = sha256(f"source:sha256:{digest}:/nix/store:source".encode("ascii")).digest()
    folded = bytearray(20)
    for index, value in enumerate(raw):
        folded[index % len(folded)] ^= value
    return STORE + cache["nix32"](folded) + "-source"


def output_spec(row, path, cache):
    fields = row["published_descriptor"]
    nar_hash = fields["nar_hash_nix32"]
    nar_digest = cache["hash_from_nix32"](nar_hash).hex()
    file_digest = cache["hash_from_nix32"](fields["file_hash"]).hex()
    require(fields["store_path"] == path and fields["references"] == [] and fields["references_field_present"] is True
            and fields["content_address"] == "fixed:r:" + nar_hash and fields["compression"] == "xz"
            and fields["object"] == f"nar/{fields['file_hash'][7:]}.nar.xz"
            and type(fields["file_size"]) is int and type(fields["nar_size"]) is int
            and 0 < fields["file_size"] <= MAX_SOURCE_COMPRESSED and 0 < fields["nar_size"] <= MAX_SOURCE_NAR
            and fixed_source_path(nar_digest, cache) == path and len(fields["signatures"]) == 1
            and fields["advertised_deriver"] == ALTERNATE_SOURCE_RECIPE,
            "NSS published source descriptor scope differs")
    signer, signature = fields["signatures"][0].split(":", 1)
    require(signer == cache["CACHE_KEY_ID"], "Unexpected NSS source descriptor signer")
    return {"store_path": path, "nar_sha256": nar_digest, "nar_size": fields["nar_size"],
            "file_sha256": file_digest, "file_size": fields["file_size"],
            "references": [], "url": cache["CACHE_ORIGIN"] + "/" + fields["object"], "signature": signature,
            "advertised_deriver": fields["advertised_deriver"], "descriptor_body_sha256": row["body_sha256"],
            "fingerprint": ";".join(("1", path, nar_hash, str(fields["nar_size"]), ""))}


def specifications(packet, trace, response, cache, transport):
    evidence = packet["trace"]
    owner = evidence["candidate_owner"]
    source_recipe, source_path = trace["SOURCE_RECIPE"], trace["SOURCE_PATH"]
    require(packet["source_graph_sha256"] == trace["SOURCE_GRAPH"] and evidence["source_input_recipe"] == source_recipe
            and evidence["declared_source_path"] == source_path and evidence["source_input_label"] == "out"
            and evidence["certificate_relative_path"] == trace["CERTDATA_FILE"]
            and evidence["original_image_has_source_recipe"] is False and evidence["original_image_has_source_path"] is False
            and owner["registered_deriver"] is None and owner["id"] == trace["OWNER_ID"]
            and owner["store_path"] == trace["OWNER_PATH"] and owner["advertised_recipe"] == trace["OWNER_RECIPE"]
            and owner["active_profile"] is True,
            "Selected NSS source scope differs")
    controls = [(origin, path) for origin, (_, path) in transport["ORIGINS"].items()]
    schedule = controls + [(origin, path) for origin in transport["ORIGINS"] for path in (source_recipe, source_path)]
    rows = packet["positive_controls"] + packet["observations"]
    require(len(rows) == len(schedule) == 6 and len(packet["positive_controls"]) == len(controls) == 2, "NSS descriptor schedule differs")
    selected = {}
    for index, (request, row) in enumerate(zip(schedule, rows)):
        original = dict(row)
        original.pop("published_descriptor", None)
        checked = response["observe_descriptor"](original, request, None, cache, transport)
        origin, path = request
        require(index >= 2 or checked["state"] == "descriptor_present", "NSS descriptor positive control failed")
        if index >= 2 and origin == "supabase":
            require(checked["state"] == "not_found", "Unexpected NSS Supabase cache observation")
        elif index >= 2:
            require(row["state"] == "descriptor_present", "Expected NSS cache descriptor is unavailable")
            selected[path] = cache["decode_descriptor"](original, transport) if path == source_recipe else output_spec(checked, path, cache)
        require(original == row if path == source_recipe else checked == row, "NSS descriptor replay differs")
    require(selected.keys() == {source_recipe, source_path}, "NSS cache publication inventory differs")
    return selected[source_recipe], selected[source_path]


def receipt(args, specification, cache, transport):
    if args.download is None:
        with args.responses.open("rb") as source:
            raw = source.read(MAX_RECEIPT + 1)
        require(len(raw) <= MAX_RECEIPT, "NSS recipe response exceeds its bound")
        return raw
    require(not os.path.lexists(args.download), "NSS recipe receipt already exists")
    packet = {"trace_sha256": TRACE, "curl_version": transport["curl_version"](), "recipe": cache["fetch"](specification, transport)}
    raw = (json.dumps(packet, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("ascii")
    require(len(raw) <= MAX_RECEIPT, "NSS recipe response exceeds its bound")
    with tempfile.NamedTemporaryFile(dir=args.download.parent) as pending:
        pending.write(raw)
        pending.flush()
        os.fsync(pending.fileno())
        os.link(pending.name, args.download)
    return raw


def bind_recipe(text, spec, source, coord, reader, dependency):
    meta = dependency["observed_recipe"](text, spec, coord, reader)
    outputs, _, env, platform = coord["parse_recipe"](text, reader)
    require(meta["recipe_sha256"] == NSS_RECIPE_TEXT and platform == "aarch64-linux"
            and outputs == {"out": [source["store_path"], "r:sha256", source["nar_sha256"]]},
            "NSS source recipe fixed output differs from the signed metadata")
    details = coord["fixed_source"](outputs["out"], env)
    require(details["state"] == "fixed_source_coordinates" and details["hash_mode"] == "recursive"
            and details["sha256"] == source["nar_sha256"] and details["revision"] == NSS_REVISION
            and details["urls"] == [NSS_ARCHIVE] and details["post_fetch_sha256"] == ROOT_STRIP,
            "NSS source recipe coordinates differ")
    return {"recipe": meta, "fixed_source": details}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--download", type=Path)
    mode.add_argument("--responses", type=Path)
    args = parser.parse_args()
    evidence = Path(__file__).resolve().parents[1]
    try:
        trace_dir = evidence / "P0-05-postgres-nss-source-trace"
        trace = trace_reader(trace_dir / "discover.py")
        cache_dir = evidence / "P0-05-postgres-cached-recipes"
        cache = trace["cache_reader"](cache_dir / "verify.py")
        response = cache["load_reviewed"](evidence / "P0-05-postgres-unmatched-output-cache" / "discover.py", trace["RESPONSE"])
        transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
        recipe = cache["load_reviewed"](evidence / "P0-05-postgres-advertised-recipe-bytes" / "verify.py", RECIPE_TOOL)
        coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
        reader = cache["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
        dependency = cache["load_reviewed"](evidence / "P0-05-postgres-cached-dependencies" / "verify.py", recipe["DEPENDENCIES"])
        nar = cache["load_reviewed"](evidence / "P0-05-postgres-recursive-source-notices" / "verify.py", cache["NAR_TOOL"])
        report = cache["decode_receipt"](response["pinned_file"](trace_dir / "observations.json", TRACE))
        spec, source = specifications(report, trace, response, cache, transport)
        cache["verified_signatures"]({spec["store_path"]: spec, source["store_path"]: source}, cache_dir / "check-signatures.swift")
        raw = receipt(args, spec, cache, transport)
        observed = cache["decode_receipt"](raw)
        require(isinstance(observed, dict) and observed.keys() == {"trace_sha256", "curl_version", "recipe"}
                and observed["trace_sha256"] == TRACE, "NSS source recipe receipt scope differs")
        version = observed["curl_version"]
        parsed = re.fullmatch(r"([0-9]{1,3})\.([0-9]{1,3})\.([0-9]{1,3})", version) if isinstance(version, str) else None
        require(parsed is not None and tuple(map(int, parsed.groups())) >= (8, 4, 0), "NSS source receipt curl version differs")
        row = observed["recipe"]
        recipe["validate_download"](row, spec, response["valid_http_metadata"])
        require(cache["complete_download"](row, spec, transport), "NSS source recipe transfer is unconfirmed")
        encoded = row["compressed_base64"]
        require(isinstance(encoded, str) and len(encoded) == 4 * ((spec["file_size"] + 2) // 3), "NSS recipe response length differs")
        compressed = b64decode(encoded, validate=True)
        require(b64encode(compressed).decode("ascii") == encoded, "NSS recipe response encoding differs")
        text = cache["extract_recipe"](compressed, spec, nar["NarReader"])
        details = bind_recipe(text, spec, source, coord, reader, dependency)
        print(json.dumps({"trace_sha256": TRACE, "download_receipt_sha256": sha256(raw).hexdigest(),
                          "recipe_descriptor": spec, "source_descriptor": source, "verified_signer": cache["CACHE_KEY_ID"],
                          "coordinates": details}, indent=2, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, SyntaxError, RecursionError, lzma.LZMAError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
