"""Verify the exact GMP source via its authenticated recipe's GNU mirror."""

import argparse
import ast
from datetime import datetime, timezone
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile


RESOLVED = "58b68fe3f4483b30c6d465b554d44d195eccf30f0d2dd9cdeb49a81449aadcfd"
RESOLVED_TOOL = "94509292c18a5a723587c3fdb730806c3dfe16479a5c033142a9bb5a07bc9490"
FLAT_TOOL = "ad54cb3c13a17acbc4c6be5cae9e3d29bb1711a8cac21a6bdc0da9e7845f10d8"
PREVIOUS = "ef47ecb0b062158bcc6d7f6754d05efd3c655703db8b17480e1521825c4b6693"
PREVIOUS_NOTICES = "b3e7af703c768e5957d8fb6154aa053b828928960d68512762ac10e3cbe09e6d"
OBSERVATION = "6d4b56d1f58cffc80a2eed5655ebaa1ae45e3a0a005ae857d907217f6af1201a"
SOURCE = "/nix/store/n1djrrflvxnwdd735304l23r2qdnjrm6-gmp-6.3.0.tar.bz2"
SOURCE_SHA = "ac28211a7cfb609bae2e2c8d6058d66c8fe96434f740cf6fe2e47b000d1c20cb"
RECIPE = "/nix/store/k224p6ycqqcw5jad58yvw8arcdm0wa2d-gmp-6.3.0.tar.bz2.drv"
RECIPE_SHA = "a8aacf7494e878f711c5ef758abb7938aebbc3504625826c1095991cc77e0bee"
OLD_RECIPE = "/nix/store/z4x4wa4ahsc6xn40j847dsrnagxd41w0-gmp-6.3.0.tar.bz2.drv"
OLD_RECIPE_SHA = "b6c2fbf4e3b0933cb43f34bef4481d004eca75703694e19cc073e5d4e4faa096"
OWNER_ID = "97d3452c4b8727ce"
OLD_OWNER_ID = "cf33966d842ab2dc"
OWNER_RECIPE = "/nix/store/yafqq57asvxr8viyk2qw3rhv07lcqywb-gmp-with-cxx-6.3.0.drv"
OWNER_RECIPE_SHA = "6950e7889cc23c998728cedd059ac313b36737032350af97b93154534c315026"
OWNER_NAR_SHA = "sha256:52a70c7df9fd9a93f1960ffaa493e5fac90e604ef68e23cea5c326e28c524dd1"
OLD_OWNER_PATH = "/nix/store/1qhz8fshzn41sk26pyvc30cpg7b837cf-gmp-with-cxx-6.3.0"
FETCHZIP_TOOL = "6495544c1d9859ecc43b24e8628d17d8ca797824166b4e7b2fed33dc2934dd18"
GNU_MIRROR = "mirror://gnu/gmp/gmp-6.3.0.tar.bz2"
GNU_HTTPS = "https://ftp.gnu.org/gnu/gmp/gmp-6.3.0.tar.bz2"
FTP_FALLBACK = "ftp://ftp.gmplib.org/pub/gmp-6.3.0/gmp-6.3.0.tar.bz2"
FIXED_SCOPE = {"state": "fixed_hash_without_safe_origin", "hash_mode": "flat", "sha256": SOURCE_SHA}
NOTICE_PATHS = {"gmp-6.3.0/COPYING", "gmp-6.3.0/COPYING.LESSERv3"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def resolved_reader(evidence):
    filename = evidence / "P0-05-postgres-resolved-cache-sources" / "verify.py"
    source = filename.read_bytes()
    require(sha256(source).hexdigest() == RESOLVED_TOOL, "Changed reviewed source-coordinate verifier")
    result = {"__name__": "p0_reviewed_reader", "__file__": str(filename)}
    exec(compile(source, str(filename), "exec"), result)
    return result


def checked_owner(report):
    relevant = [owner for owner in report["owners"].values() if any(item["path"] == SOURCE for item in owner["sources"])]
    require(len(relevant) == 1 and relevant[0] == report["owners"][OWNER_ID], "GMP owner scope differs")
    owner = relevant[0]
    require(owner["id"] == OWNER_ID and owner["active_profile"] is True and owner["name"] == "gmp-with-cxx" and owner["version"] == "6.3.0"
            and owner["store_path"] == "/nix/store/s48kpwzasghzwp1skd4mdrn5m52h54m7-gmp-with-cxx-6.3.0"
            and owner["deriver"] == OWNER_RECIPE and owner["deriver_sha256"] == OWNER_RECIPE_SHA
            and owner["registered_nar_hash"] == OWNER_NAR_SHA and owner["state"] == "declared_sources_unresolved",
            "Wrong recovered GMP owner")
    source, = owner["sources"]
    require(source["deriver"] == RECIPE and source["deriver_sha256"] == RECIPE_SHA and source["path"] == SOURCE
            and source["platform"] == "aarch64-linux" and source["output"] == "out" and source["present_in_copy_layer"] is False
            and all(source[field] == value for field, value in FIXED_SCOPE.items()), "Wrong recovered GMP source")
    return {key: owner[key] for key in ("id", "name", "version", "store_path", "deriver", "deriver_sha256", "registered_nar_hash")}


def checked_owner_recipe(raw, verified, owner, coord, reader):
    outputs, dependencies, env, platform = coord["parse_recipe"](raw, reader)
    cached_owners = verified["owners"]
    require(sha256(raw).hexdigest() == OWNER_RECIPE_SHA == verified["recipe_sha256"] == owner["deriver_sha256"]
            and verified["state"] == "recipe_verified" and platform == "aarch64-linux"
            and len(cached_owners) == 1 and all(cached_owners[0][field] == owner[field] for field in ("id", "name", "version", "store_path"))
            and outputs["out"][0] == owner["store_path"] and dependencies.get(RECIPE) == ["out"]
            and coord["declared_paths"](coord["attributes"](env)) == [SOURCE], "GMP owner recipe or selected source input differs")


def checked_recipe(raw, coord, reader, fetchurl):
    outputs, _, env, platform = coord["parse_recipe"](raw, reader)
    attrs = coord["attributes"](env)
    command = ast.parse(raw.decode("utf-8"), mode="eval").body.args
    builder, arguments = (ast.literal_eval(field) for field in command[4:6])
    require(sha256(raw).hexdigest() == RECIPE_SHA and platform == "aarch64-linux"
            and outputs == {"out": [SOURCE, "sha256", SOURCE_SHA]} and set(env) == {"__json", "out"} and env["out"] == SOURCE
            and builder == attrs["builder"] == fetchurl["FETCHZIP_BUILDER"] and arguments == fetchurl["FETCHZIP_ARGUMENTS"]
            and attrs["urls"] == [GNU_MIRROR, FTP_FALLBACK] and "url" not in attrs
            and attrs["executable"] is False and attrs["downloadToTemp"] is False and attrs["patches"] == []
            and attrs["postFetch"] == "" and attrs["curlOpts"] == "" and attrs["curlOptsList"] == []
            and coord["fixed_source"](outputs["out"], env) == FIXED_SCOPE, "Authenticated GMP recipe or origin vector differs")


def checked_observation(row):
    timestamp = datetime.fromisoformat(row["observed_at_utc"])
    numeric = {"curl_exit": 0, "http_status": 200, "redirect_count": 0, "body_bytes": 2643888}
    require(row["url"] == GNU_HTTPS and row["declared_url"] == GNU_MIRROR and row["remote_host"] == "ftp.gnu.org"
            and row["content_type"] == "application/x-bzip2" and row["body_sha256"] == SOURCE_SHA
            and timestamp.tzinfo == timezone.utc and all(type(row[key]) is int and row[key] == value for key, value in numeric.items()),
            "GMP HTTPS response observation differs")


def previous_notices(evidence, tools, current):
    prior = tools["locked_json"](evidence / "verification.json", PREVIOUS)
    previous = prior["sources"][OLD_RECIPE]
    source = previous["source"]
    require(previous["state"] == "source_notices_retained" and source["deriver"] == OLD_RECIPE
            and source["deriver_sha256"] == OLD_RECIPE_SHA and source["platform"] == "builtin"
            and source["path"] == SOURCE and source["sha256"] == SOURCE_SHA and source["hash_mode"] == "flat"
            and previous["archive_bytes"] == 2643888 and [item["id"] for item in previous["owners"]] == [OLD_OWNER_ID]
            and [item["store_path"] for item in previous["owners"]] == [OLD_OWNER_PATH]
            and {row["path"] for row in previous["notices"]} == set(current) == NOTICE_PATHS and len(previous["notices"]) == 2,
            "Earlier GMP notice binding differs")
    archive_contents = (evidence / "source-notices.tar.gz").read_bytes()
    require(sha256(archive_contents).hexdigest() == PREVIOUS_NOTICES == prior["notice_archive_sha256"], "Earlier notice archive differs")
    with tarfile.open(fileobj=BytesIO(archive_contents), mode="r:gz") as archive:
        for row in previous["notices"]:
            original = current[row["path"]]
            artifact = archive.getmember(row["artifact_path"])
            require(row["artifact_path"] == SOURCE_SHA + "/" + row["path"] and artifact.isfile()
                    and row["size"] == artifact.size == len(original) and row["sha256"] == sha256(original).hexdigest(),
                    "GMP notice bytes differ from the previous receipt")
            with archive.extractfile(artifact) as content:
                require(content.read() == original, "GMP source notice bytes differ from the retained file")
    return previous


def collect(evidence, archive):
    parent = evidence.parent
    prior = resolved_reader(parent)
    owner = prior["owner_reader"](parent)
    cache = owner["read_reviewed"](parent / "P0-05-postgres-cached-recipes" / "verify.py", owner["CACHED_TOOL"])
    coord = cache["load_reviewed"](parent / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    tools = coord["load_reviewed"](parent / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = coord["load_reviewed"](parent / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    flat = cache["load_reviewed"](parent / "P0-05-postgres-flat-source-notices" / "verify.py", FLAT_TOOL)
    fetchurl = cache["load_reviewed"](parent / "P0-05-postgres-recovered-recursive-notices" / "verify.py", FETCHZIP_TOOL)
    owners = tools["locked_json"](parent / "P0-05-postgres-resolved-cache-sources" / "verification.json", RESOLVED)
    selected = checked_owner(owners)
    owner_files, owner_rows = owner["recovered_recipes"](parent, cache, coord, tools, reader)
    checked_owner_recipe(owner_files[OWNER_RECIPE], owner_rows[OWNER_RECIPE], selected, coord, reader)
    recipes = prior["authenticated_dependencies"](parent, cache, coord, tools, reader)
    checked_recipe(recipes[RECIPE], coord, reader, fetchurl)
    probe = tools["locked_json"](evidence / "observation.json", OBSERVATION)
    checked_observation(probe)
    require(archive.is_file() and not archive.is_symlink() and archive.stat().st_size == probe["body_bytes"], "Unexpected GMP source file")
    with tempfile.TemporaryFile() as snapshot, archive.open("rb") as content:
        require(tools["read_digest"](content, snapshot) == SOURCE_SHA and snapshot.tell() == probe["body_bytes"], "GMP archive digest differs")
        snapshot.seek(0)
        files, skipped = flat["scan_archive"](snapshot, tools["path_parts"])
    require(not skipped, "GMP archive has unavailable notice members")
    previous = previous_notices(parent / "P0-05-postgres-flat-source-notices", tools, files)
    return {"source_coordinate_report_sha256": RESOLVED, "previous_source_report_sha256": PREVIOUS,
            "previous_notice_archive_sha256": PREVIOUS_NOTICES, "observation_sha256": OBSERVATION,
            "source_coordinate_status": FIXED_SCOPE["state"], "source": SOURCE, "source_sha256": SOURCE_SHA,
            "recovered_owner": selected, "recovered_source_recipe": RECIPE, "recovered_source_recipe_sha256": RECIPE_SHA,
            "owner_source_binding": {"declared_path": SOURCE, "source_derivation": RECIPE, "selected_output": "out"},
            "previous_owners": previous["owners"], "previous_source_recipe": OLD_RECIPE,
            "declared_origins": [GNU_MIRROR, FTP_FALLBACK], "verified_https_observation": probe, "notices": previous["notices"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(collect(Path(__file__).resolve().parent, args.archive), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, SyntaxError, tarfile.TarError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
