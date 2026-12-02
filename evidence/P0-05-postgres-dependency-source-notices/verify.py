"""Bind three PostgreSQL candidate dependencies to reviewed source notices."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import stat
import struct
import tarfile
import zlib


IMAGE = "0500b43fad8e9ea118e3f4ea00f3ead8f6c43bea97c62ddf8fe706139f2f1484"
COVERAGE_TOOL = "054ae20810b2cc70344a484ad7b43c32c60c2f100eceb730fde0f6af00d5628c"
MAX_BYTES = 1024 * 1024
RECIPE_COMPONENT = "dependency-source-recipes"
XML_COMPONENT = "libxml2-source-exception"
ZSTD_COMPONENT = "recovered-recursive-notices"
KEYUTILS_COMPONENT = "flat-source-notices"
OWNER_IDS = {
    "libxml2": "62fed51f6e127fdc",
    "zstd": "6debaed174a64cc3",
    "keyutils": "d957cefd2915936d",
    "publicsuffix-list-0": "92cb55d5c28753a6",
}
PINS = {
    RECIPE_COMPONENT: (
        "b3ce4871f7334a8563e461a8c2a33afdb0e89f4c", "ec561d8a7c331bbaa7eb3d8918135c1553d1253cb28d35fb8030953781434823",
        "b37ef9e5504e6679c50263acffe7c9f408edebe5a46bfe646b7370badd70ca30", "479c7f91f15b4535f70955ad48a6ca7c0c1460fbcdcdc4ffe0e8de1023a0e110",
    ),
    XML_COMPONENT: (
        "6aa334da8b3e79b7e781f65c69f4a1ed71ae8970", "222c8db6d724d2f51a454edfa28c97670d78e924239fa555a28e9ac47cd1bb9f",
        "399e16331a3a8b26d8f55d18d5aa2ab04965b3bff212e63a5fddc2ffe5f459a7", "4238120ceb126dc0728724c1cfd46cfdbb9fa68ec21f49810ff0823fdb9974aa",
    ),
    ZSTD_COMPONENT: (
        "f3a317a8a7a305aa3863c9b7eb715d4cafdf8541", "33bc0bbbf0b71db2c112e29c310f3c4cba65b8237b9964af403f027be99f780b",
        "4be382ca101792388d7b7e00b2b9452bc67de521d59cd34a751de4667db42044", "eedd3d1e190383c6df1ddd43e41302dd6b57fa414e97810413e04c434592bf57",
    ),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path, limit=MAX_BYTES):
    path = path.absolute()
    require(".." not in path.parts and bool(path.name), f"Invalid evidence path {path}")
    directory_flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    parent = os.open(path.anchor, directory_flags)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, directory_flags, dir_fd=parent)
            os.close(parent)
            parent = child
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    finally:
        os.close(parent)
    with os.fdopen(descriptor, "rb") as source:
        info = os.fstat(source.fileno())
        require(stat.S_ISREG(info.st_mode) and 0 < info.st_size <= limit, f"Invalid evidence file {path.name}")
        raw = source.read(limit + 1)
    require(len(raw) == info.st_size, f"Evidence size changed for {path.name}")
    return raw


def pinned(path, digest):
    raw = read(path)
    require(sha256(raw).hexdigest() == digest, f"Reviewed evidence bytes differ at {path.name}")
    return raw


def reviewed_tool(path, digest):
    namespace = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(pinned(path, digest), str(path), "exec"), namespace)
    return namespace


def component_name(name):
    return "P0-05-postgres-" + name


def component(evidence, name, pins):
    revision, report_hash, review_hash, test_hash = pins
    label = component_name(name)
    root = evidence / label
    report = json.loads(pinned(root / "verification.json", report_hash))
    review = json.loads(pinned(root / "independent-review.json", review_hash))
    test = json.loads(pinned(root / "independent-test.json", test_hash))
    require(review_hash != test_hash and review["revision"] == test["revision"] == revision
            and review["verdict"] == test["verdict"] == "GREEN",
            f"Independent evidence differs for {label}")
    return report, review, test, {
        "component": label, "revision": revision, "report_sha256": report_hash,
        "review_sha256": review_hash, "test_sha256": test_hash,
    }


def recipe_evidence(evidence):
    label = component_name(RECIPE_COMPONENT)
    report, review, test, proof = component(evidence, RECIPE_COMPONENT, PINS[RECIPE_COMPONENT])
    require(review["component"] == test["component"] == label and review["role"] == "independent_code_review"
            and test["role"] == "independent_tester"
            and review["review_artifacts_sha256"][f"evidence/{label}/verification.json"]
            == test["frozen_inputs"]["verification.json"]["sha256"] == proof["report_sha256"]
            and report["image_sha256"] == IMAGE and report["owners"].keys() == set(OWNER_IDS.values())
            and report["state_counts"] == {"recipe_verified": 4}
            and report["verified_recipe_descriptor_signatures"] == report["verified_source_descriptor_signatures"] == 4,
            "Reviewed four-child recipe scope differs")
    return report["owners"], proof


def source_output(owner, name, mode):
    source = owner["source_descriptor"]
    output = {"path": source["store_path"], "hash_mode": mode, "sha256": source["output_sha256"]}
    coordinates = owner["declared_coordinates"]
    require(owner["id"] == OWNER_IDS[name] and owner["name"] == name and owner["active_profile"] is True
            and owner["registered_deriver"] is None and owner["state"] == "recipe_verified"
            and owner["verified_signer"] == "cache.nixos.org-1"
            and owner["input_reference_state"] == "fixed_source_output_verified" and owner["source_input_label"] == "out"
            and owner["source_input_recipe"] == owner["recipe_descriptor"]["store_path"]
            and owner["fixed_output"] == output and owner["declared_source_path"] == output["path"]
            and source["hash_mode"] == coordinates["hash_mode"] == mode and coordinates["sha256"] == output["sha256"]
            and type(source["nar_size"]) is int and source["nar_size"] > 0,
            f"Candidate source output differs for {name}")
    return output


def matched_nar(source, actual):
    require(actual == {"hash": "sha256:" + source["nar_sha256"], "size": source["nar_size"]},
            "Observed bytes and signed NAR identity differ")


def libxml_notice(evidence, owner):
    name = "libxml2"
    label = component_name(XML_COMPONENT)
    output = source_output(owner, name, "recursive")
    source = owner["source_descriptor"]
    report, review, test, proof = component(evidence, XML_COMPONENT, PINS[XML_COMPONENT])
    notice = report["notice"]
    cached = report["verified_cache_descriptor"]
    actual = report["tree"]["actual_nar"]
    require(review["role"] == "independent_code_review" and review["component"] == test["scope"] == label
            and test["test_kind"] == "independent testing on read-only exact Git archive"
            and review["sha256"]["verification.json"] == test["outputs"]["report_sha256"] == proof["report_sha256"]
            and review["sha256"]["Copyright"] == test["outputs"]["copyright_sha256"] == notice["sha256"]
            and report["tree"]["state"] == "source_tree_verified" and report["tree"]["skipped"] == []
            and report["source_coordinate_status"] == owner["declared_coordinates"]["state"] == "fixed_hash_without_safe_origin"
            and report["source"] == cached["store_path"] == output["path"]
            and actual["hash"] == "sha256:" + output["sha256"]
            and cached["nar_size"] == source["nar_size"] and cached["signer"] == owner["verified_signer"]
            and cached["fingerprint_sha256"] == sha256(source["fingerprint"].encode("ascii")).hexdigest()
            and cached["references"] == [] and report["image_recipe"] != owner["source_input_recipe"]
            and notice["path"] == f"{report['tree']['archive_root']}/Copyright",
            "Libxml2 recursive tree, notice or distinct recipe identity differs")
    matched_nar(source, actual)
    body = pinned(evidence / label / "Copyright", notice["sha256"])
    require(len(body) == notice["bytes"], "Libxml2 notice size differs")
    return output, actual, [{**notice, "artifact_path": "Copyright"}], {
        **proof, "earlier_source_recipe": report["image_recipe"], "earlier_cache_deriver_hint": cached["cache_deriver"],
        "earlier_source_origin_state": report["source_coordinate_status"],
        "upstream_url": report["declared_archive"]["url"],
    }


def verify_notice_archive(evidence, name, report, coverage, portable):
    packed = pinned(evidence / component_name(name) / "source-notices.tar.gz", report["notice_archive_sha256"])
    sources, expected = coverage["selected_notices"](coverage["sources"](report, name))
    coverage["verify_archive"](packed, expected, portable)
    return sources


def zstd_notice(evidence, owner, coverage, portable):
    name = "zstd"
    label = component_name(ZSTD_COMPONENT)
    output = source_output(owner, name, "recursive")
    report, review, test, proof = component(evidence, ZSTD_COMPONENT, PINS[ZSTD_COMPONENT])
    test_files = {Path(row["path"]).name: row["sha256"] for row in test["artifacts"]}
    archive_hash = report["notice_archive_sha256"]
    require(review["role"] == "independent_code_review" and review["component"] == label
            and test["scope"] == "P0-05 recovered PostgreSQL recursive-source notices"
            and test["documented_replay_byte_identical"] is True
            and review["sha256"]["verification.json"] == test_files["replayed-verification.json"] == proof["report_sha256"]
            and review["sha256"]["source-notices.tar.gz"] == test_files["replayed-source-notices.tar.gz"] == archive_hash,
            "Reviewed zstd source and archive evidence differs")
    notices = verify_notice_archive(evidence, ZSTD_COMPONENT, report, coverage, portable)[output["path"]]["notices"]
    prior = report["sources"][output["path"]]
    source = prior["source"]
    coordinates = owner["declared_coordinates"]
    actual = prior["actual_nar"]
    require(prior["state"] == "source_tree_verified" and prior["skipped"] == []
            and {field: source[field] for field in coordinates} == coordinates
            and source["output"] == owner["source_input_label"] and source["deriver"] != owner["source_input_recipe"]
            and actual["hash"] == "sha256:" + output["sha256"]
            and {Path(notice["artifact_path"]).name for notice in notices} == {"COPYING", "LICENSE"} and len(notices) == 2,
            "Zstd recursive output or originating notice paths differ")
    matched_nar(owner["source_descriptor"], actual)
    return output, actual, notices, {
        **proof, "earlier_source_recipe": source["deriver"], "notice_archive_sha256": archive_hash,
        "upstream_urls": source["urls"],
    }


def regular_nar(raw):
    # A flat source is a single regular nonexecutable file with aligned NAR fields.
    fields = (b"nix-archive-1", b"(", b"type", b"regular", b"contents", raw, b")")
    nar = b"".join(struct.pack("<Q", len(field)) + field + bytes(-len(field) % 8) for field in fields)
    return {"hash": "sha256:" + sha256(nar).hexdigest(), "size": len(nar)}


def verify_flat_notices(raw, notices):
    expected = {item["path"]: item for item in notices}
    require(len(expected) == len(notices) == 2 and set(expected) == {
        "keyutils-1.6.3/LICENCE.GPL", "keyutils-1.6.3/LICENCE.LGPL"
    }, "Keyutils retained source notice paths differ")
    seen = set()
    with tarfile.open(fileobj=BytesIO(raw), mode="r:gz") as archive:
        for member in archive:
            if member.name in expected:
                notice = expected[member.name]
                require(member.name not in seen and member.isfile() and member.sparse is None
                        and member.size == notice["size"], "Keyutils source notice member inventory differs")
                with archive.extractfile(member) as source:
                    body = source.read(member.size + 1)
                require(len(body) == member.size and sha256(body).hexdigest() == notice["sha256"],
                        "Keyutils original source notice differs")
                seen.add(member.name)
    require(seen == expected.keys(), "Keyutils source archive lacks a retained notice")


def keyutils_notice(evidence, owner, filename, coverage, portable):
    name = "keyutils"
    output = source_output(owner, name, "flat")
    label = component_name(KEYUTILS_COMPONENT)
    report, review, test, proof = component(evidence, KEYUTILS_COMPONENT, coverage["SCOPES"][KEYUTILS_COMPONENT])
    coverage["bind_roles"](KEYUTILS_COMPONENT, label, review, test)
    archive_hash = report["notice_archive_sha256"]
    hashes = (proof["report_sha256"], archive_hash, proof["report_sha256"], archive_hash)
    reports = (review, review, test, test)
    fields = coverage["ARTIFACT_PROOFS"][KEYUTILS_COMPONENT]
    require(all(coverage["proof_value"](row, field) == digest for row, field, digest in zip(reports, fields, hashes)),
            "Reviewed Keyutils source and archive evidence differs")
    notices = verify_notice_archive(evidence, KEYUTILS_COMPONENT, report, coverage, portable)[output["path"]]["notices"]
    matching = [row for row in report["sources"].values() if row["source"]["path"] == output["path"]]
    require(len(matching) == 1, "Keyutils earlier flat source identity is ambiguous")
    prior = matching[0]
    source = prior["source"]
    coordinates = owner["declared_coordinates"]
    require(prior["state"] == "source_notices_retained" and prior["acquisition"] == "verified_download"
            and prior["skipped"] == [] and {field: source[field] for field in coordinates} == coordinates
            and source["output"] == owner["source_input_label"] and source["deriver"] != owner["source_input_recipe"],
            "Keyutils flat archive coordinates or originating recipe differ")
    raw = pinned(filename, output["sha256"])
    require(len(raw) == prior["archive_bytes"], "Keyutils flat archive length differs")
    actual = regular_nar(raw)
    matched_nar(owner["source_descriptor"], actual)
    verify_flat_notices(raw, prior["notices"])
    return output, actual, notices, {
        **proof, "earlier_source_recipe": source["deriver"], "notice_archive_sha256": archive_hash,
        "upstream_urls": source["urls"], "flat_archive_bytes": len(raw),
    }


def association(owner, observation):
    output, actual_nar, notices, source_evidence = observation
    owner_fields = ("id", "name", "version", "active_profile", "store_path", "registered_deriver", "registered_nar_hash",
                    "candidate_recipe", "candidate_recipe_sha256", "candidate_output", "source_input_recipe",
                    "source_input_label", "recipe_sha256")
    return {
        "candidate_owner": {name: owner[name] for name in owner_fields},
        "source_output": output, "actual_nar": actual_nar,
        "published_deriver_hint": owner["source_descriptor"]["published_deriver_hint"],
        "signed_output_fingerprint": owner["source_descriptor"]["fingerprint"],
        "notices": notices, "notice_evidence": source_evidence,
        "installed_build_attribution": None, "installed_patch_attribution": None, "linked_notice_attribution": None,
    }


def collect(evidence, keyutils_archive):
    coverage = reviewed_tool(evidence / component_name("candidate-notice-coverage") / "verify.py", COVERAGE_TOOL)
    portable = reviewed_tool(evidence / component_name(KEYUTILS_COMPONENT) / "verify.py", coverage["FLAT_READER"])["claim_output_path"]
    owners, recipes = recipe_evidence(evidence)
    xml, zstd, keyutils = (owners[OWNER_IDS[name]] for name in ("libxml2", "zstd", "keyutils"))
    rows = {
        xml["id"]: association(xml, libxml_notice(evidence, xml)),
        zstd["id"]: association(zstd, zstd_notice(evidence, zstd, coverage, portable)),
        keyutils["id"]: association(keyutils, keyutils_notice(evidence, keyutils, keyutils_archive, coverage, portable)),
    }
    require(len(rows) == 3 and len({row["source_output"]["path"] for row in rows.values()}) == 3,
            "Candidate source notice inventory differs")
    return {
        "image_sha256": IMAGE, "scope": "candidate_fixed_source_notices", "recipe_evidence": recipes,
        "candidate_owner_count": len(rows), "source_notice_count": sum(len(row["notices"]) for row in rows.values()),
        "candidate_owners": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keyutils-archive", type=Path, required=True)
    args = parser.parse_args()
    try:
        evidence = Path(__file__).resolve().parents[1]
        print(json.dumps(collect(evidence, args.keyutils_archive), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, KeyError, TypeError, IndexError, AttributeError, ValueError, RecursionError,
            tarfile.TarError, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
