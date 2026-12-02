"""Join exact PostgreSQL candidate source coordinates to verified notice bytes."""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import tarfile
import zlib


GRAPH = "d7f06a35daae4ea5520af2a25d3cf8da86e09bb4f1f8309f344aa179a02ce369"
FLAT_READER = "ad54cb3c13a17acbc4c6be5cae9e3d29bb1711a8cac21a6bdc0da9e7845f10d8"
NSS_SOURCE = "/nix/store/6f5hzr8ripy2zf6vq6vxmhr8648bc28v-source"
NSS_DECLARATION = "/nix/store/474wql030ic28yyj0srcrlvriym55yii-nss-cacert-certdata-3.117"
STORE = re.compile(r"/nix/store/[0-9abcdfghijklmnpqrsvwxyz]{32}-[A-Za-z0-9+._?=-]+")
HEX = re.compile(r"[0-9a-f]{64}")
MAX_INPUT = 1024 * 1024
MAX_TAR = 8 * 1024 * 1024
SCOPES = {
    "flat-source-notices": (
        "6cc5af851070dd8a4b974c3564810fc846b3d0f0", "ef47ecb0b062158bcc6d7f6754d05efd3c655703db8b17480e1521825c4b6693",
        "30594e101603258306051ef5a513371467f63bb62b38b5f27392cf4d8965f0e4", "b8db3b3391799f4ac597968cdeb881dbbd4bb568dfcc38fa0a08a27f4de148aa"),
    "recovered-flat-notices": (
        "64ff80dc9ff04e1a96635e77e5238c16cddc609b", "d0356073e13c9fe6ebe18a0e6871d98a076d56298b02cd803806f830be3eb65b",
        "4fb3e778b60234c707f079911b042825dbff78653f28a146a3a784b146dd839d", "fe0599e4990d53ccfcfb08e482ff4f461f73561842425b41739a068b15edb74e"),
    "advertised-flat-notices": (
        "f28fa2ef5fb326a5ecfb2195a98a77c5bc404eb8", "022262e350dd67d9d7b087ea90b31e38af53b415fccb9ffefc5738839aa735dc",
        "102d097ba94efcbaa257fc734eb416616b08fbd496b3ab2be98fc40404348309", "7b47dfbfa47d72ecfcccd82a1b4309c1adc35cd4657a06cd7910bb3fc2c632b7"),
    "advertised-recursive-notices": (
        "f5195fd1e4ece2d01ccc1d3db067c48b02de1ab2", "6e38930c355ddc221b1f89da8f0bfd785cf41d4fc341a16b4e511c85c00899e5",
        "d81c5db539ec2935989421ca699788d420c2a2627e1e62252913788b026a5dbf", "b37fb7d46052b82fac996b674a8102735caedee89b1746b148f53de6b84fba5e"),
    "nss-source-notice": (
        "8979d94b2053f15d9836a4fa66af7db762b4edef", "9647640cf7ec6733fe2f2c69d6d5b2c109741bb68d7848090aaf296a8e570848",
        "6897cec7530cb76f2a8502ad3c63dcbdde707833d0c4918d69a6ff937e7a082e", "03b7818108c2e1046fd30ed78a9e00f57362930be2a5df63e42d6e21698b841a"),
}
ARTIFACT_PROOFS = {
    "flat-source-notices": (("report_sha256",), ("notice_archive_sha256",), ("files", 4, "sha256"), ("files", 5, "sha256")),
    "recovered-flat-notices": (("report_sha256",), ("notice_archive_sha256",), ("artifacts", 3, "sha256"), ("artifacts", 4, "sha256")),
    "advertised-flat-notices": (("sha256", "verification.json"), ("sha256", "source-notices.tar.gz"),
                               ("report_sha256",), ("notice_archive_sha256",)),
    "advertised-recursive-notices": (("sha256", "verification.json"), ("sha256", "source-notices.tar.gz"),
                                    ("report_sha256",), ("notice_archive_sha256",)),
    "nss-source-notice": (("review_artifacts_sha256", "evidence/P0-05-postgres-nss-source-notice/verification.json"),
                          ("review_artifacts_sha256", "evidence/P0-05-postgres-nss-source-notice/source-notices.tar.gz"),
                          ("frozen", "verification.json", "sha256"), ("frozen", "source-notices.tar.gz", "sha256")),
}
LEGACY_TESTS = {
    "flat-source-notices": ("P0-05 PostgreSQL flat-source upstream notice evidence", "verification.json", "source-notices.tar.gz"),
    "recovered-flat-notices": ("P0-05 recovered PostgreSQL flat-source notices", "replayed-verification.json", "replayed-source-notices.tar.gz"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, digest):
    with path.open("rb") as source:
        contents = source.read(MAX_INPUT + 1)
    require(len(contents) <= MAX_INPUT and sha256(contents).hexdigest() == digest, "Reviewed notice evidence bytes differ")
    return contents


def proof_value(record, fields):
    try:
        for field in fields:
            record = record[field]
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError("Notice evidence proof record differs") from error
    return record


def bind_roles(name, component, review, test):
    require(review.get("component", component) == test.get("component", component) == component
            and test.get("role", "independent_tester") == "independent_tester", "Conflicting notice evidence role or component")
    if name in LEGACY_TESTS:
        expected_scope, report_name, archive_name = LEGACY_TESTS[name]
        require(review.get("role") == "independent code review" and test.get("scope") == expected_scope,
                "Legacy notice evidence role or scope differs")
        for fields, basename in zip(ARTIFACT_PROOFS[name][2:], (report_name, archive_name)):
            address = proof_value(test, (*fields[:-1], "path"))
            require(isinstance(address, str) and Path(address).name == basename, "Legacy notice artifact identity differs")
    else:
        require(review.get("role") == "independent_code_review" and review.get("component") == component,
                "Notice code-review identity differs")
        if name == "nss-source-notice":
            require(test.get("role") == "independent_tester" and test.get("component") == component,
                    "NSS notice test identity differs")
        else:
            require(test.get("scope") == component, "Notice test scope differs")


def reviewed(evidence, name, pins):
    revision, report_sha, review_sha, test_sha = pins
    root = evidence / ("P0-05-postgres-" + name)
    report = json.loads(pinned(root / "verification.json", report_sha))
    review = json.loads(pinned(root / "independent-review.json", review_sha))
    test = json.loads(pinned(root / "independent-test.json", test_sha))
    require(review_sha != test_sha and review["revision"] == test["revision"] == revision
            and review["verdict"] == test["verdict"] == "GREEN",
            "Notice evidence review revision differs")
    bind_roles(name, root.name, review, test)
    archive_sha = report["notice_archive_sha256"]
    records = (review, review, test, test)
    expected = (report_sha, archive_sha, report_sha, archive_sha)
    for record, fields, digest in zip(records, ARTIFACT_PROOFS[name], expected):
        require(proof_value(record, fields) == digest, "Independent verdict does not bind the exact notice report and archive")
    archive = pinned(root / "source-notices.tar.gz", archive_sha)
    return report, archive, {"component": root.name, "reviewed_revision": revision, "verification_sha256": report_sha,
                             "notice_archive_sha256": report["notice_archive_sha256"], "review_sha256": review_sha, "test_sha256": test_sha}


def sources(report, name):
    if name == "nss-source-notice":
        nar = report["actual_nar"]
        require(report["source_store_path"] == NSS_SOURCE and nar["hash"].startswith("sha256:")
                and type(nar["size"]) is int and nar["size"] == 190466784, "NSS verified source identity differs")
        return [(NSS_SOURCE, "recursive", nar["hash"][7:], report["notices"], [report["candidate_owner"]])]
    matched = []
    for row in report["sources"].values():
        source = row["source"]
        mode = source["hash_mode"]
        require(mode in {"flat", "recursive"} and row["state"] == ("source_tree_verified" if mode == "recursive" else "source_notices_retained")
                and (mode == "flat" or row["actual_nar"]["hash"] == "sha256:" + source["sha256"]),
                "Notice source bytes were not verified")
        candidate_owners = row.get("candidate_owners", [])
        if "candidate_owner" in row:
            candidate_owners = [row["candidate_owner"]]
        matched.append((source["path"], mode, source["sha256"], row["notices"], candidate_owners))
    return matched


def selected_notices(rows):
    expected = {}
    indexed = {}
    for path, mode, digest, notices, owners in rows:
        require(STORE.fullmatch(path) and mode in {"flat", "recursive"} and HEX.fullmatch(digest) and path not in indexed
                and isinstance(notices, list) and notices, "Unexpected verified notice source identity")
        records = []
        for item in notices:
            artifact = item["artifact_path"]
            size = item.get("bytes", item.get("size"))
            require(("bytes" in item) != ("size" in item) and type(size) is int and 0 < size <= MAX_INPUT
                    and HEX.fullmatch(item["sha256"]) and artifact.startswith(digest + "/") and artifact not in expected,
                    "Notice byte or artifact identity differs")
            expected[artifact] = (size, item["sha256"])
            records.append({"artifact_path": artifact, "sha256": item["sha256"], "bytes": size})
        indexed[path] = {"hash_mode": mode, "sha256": digest, "notices": records, "candidate_owners": owners}
    return indexed, expected


def verify_archive(raw, expected, portable):
    with gzip.GzipFile(fileobj=BytesIO(raw), mode="rb") as source:
        expanded = source.read(MAX_TAR + 1)
    require(len(expanded) <= MAX_TAR, "Notice archive expansion exceeds its bound")
    names, paths = set(), {}
    with tarfile.open(fileobj=BytesIO(expanded), mode="r:") as archive:
        for member in archive:
            name = member.name
            require(name in expected and name not in names and member.isfile() and member.sparse is None,
                    "Notice archive member inventory differs")
            parts = tuple(name.split("/"))
            require(all(part and part not in {".", ".."} for part in parts), "Notice archive member path differs")
            portable(parts, paths)
            size, digest = expected[name]
            require(member.size == size, "Notice archive member size differs")
            with archive.extractfile(member) as source:
                data = source.read(size + 1)
            require(len(data) == size and sha256(data).hexdigest() == digest, "Notice archive member bytes differ")
            names.add(name)
        archive.fileobj.seek(archive.offset)
        require(archive.fileobj.read(1024) == bytes(1024) and not archive.fileobj.read().strip(b"\0"), "Notice archive TAR framing differs")
    require(names == expected.keys(), "Verified notice archive is incomplete")


def coverage(graph, indexed):
    new_paths = graph["new_usable_candidate_paths"]
    shared_paths = graph["shared_fixed_identity_paths"]
    require(isinstance(new_paths, list) and isinstance(shared_paths, list)
            and len(new_paths) == len(set(new_paths)) == 25 and len(shared_paths) == len(set(shared_paths)) == 13
            and new_paths == sorted(new_paths) and shared_paths == sorted(shared_paths)
            and all(STORE.fullmatch(path) for path in new_paths + shared_paths), "Candidate notice source path list differs")
    scopes = set(new_paths)
    shared = set(shared_paths)
    require(not scopes & shared and type(graph["owner_count"]) is int and graph["owner_count"] == len(graph["owners"]) == 41,
            "Reviewed candidate notice scope differs")
    rows = {}
    used = set()
    owner_paths = set()
    artifacts = set()
    attachments = Counter()
    bound_owners = defaultdict(list)
    for identifier, owner in sorted(graph["owners"].items()):
        declaration = owner["output_declaration"]
        require(owner["id"] == identifier and owner["active_profile"] is True and owner["registered_deriver"] is None
                and STORE.fullmatch(owner["store_path"]) and owner["store_path"] not in owner_paths
                and STORE.fullmatch(owner["advertised_recipe"]) and owner["advertised_recipe"].endswith(".drv")
                and declaration.keys() == {"name", "hash_algorithm", "hash"} and re.fullmatch(r"[A-Za-z0-9_+.-]+", declaration["name"])
                and declaration["hash_algorithm"] == declaration["hash"] == ""
                and len(owner["candidate_sources"]) == 1 and owner["uninspected_direct_dependencies"] == [],
                "Candidate owner declaration differs")
        owner_paths.add(owner["store_path"])
        source = owner["candidate_sources"][0]
        declared_path = source["path"]
        nss = declared_path == NSS_DECLARATION
        path = NSS_SOURCE if nss else declared_path
        require(path in indexed and (declared_path in scopes or declared_path in shared or nss)
                and source["present_in_copy_layer"] is False, "Candidate owner notice evidence is missing")
        binding = indexed[path]
        if nss:
            require(owner["name"] == "nss-cacert" and source["state"] == "no_supported_fixed_hash"
                    and binding["hash_mode"] == "recursive" and binding["candidate_owners"] == [owner],
                    "NSS candidate source notice edge differs")
        else:
            require(source["state"] == "fixed_source_coordinates"
                    and (source["hash_mode"], source["sha256"]) == (binding["hash_mode"], binding["sha256"]),
                    "Candidate source notice content identity differs")
        owner_identity = {key: owner[key] for key in ("id", "name", "version", "store_path", "advertised_recipe", "registered_deriver")}
        if declared_path in scopes:
            require(owner_identity in binding["candidate_owners"], "New candidate source notice owner differs")
            bound_owners[path].append(owner_identity)
        label = "nss_declared_extraction" if nss else ("new_candidate_source" if declared_path in scopes else "shared_fixed_source")
        used.add(path)
        attachments[label] += 1
        artifacts.update((binding["component"], item["artifact_path"]) for item in binding["notices"])
        rows[identifier] = {**owner_identity, "declared_source_path": declared_path, "verified_notice_source_path": path,
                            "verified_source_sha256": binding["sha256"], "verified_source_hash_mode": binding["hash_mode"],
                            "scope": label, "component": binding["component"], "notices": binding["notices"]}
    require(used == scopes | shared | {NSS_SOURCE} and bound_owners.keys() == scopes
            and all(indexed[path]["candidate_owners"] == owners for path, owners in bound_owners.items()),
            "Notice coverage did not reconcile all source paths and candidate owners")
    return rows, attachments, artifacts


def collect(evidence):
    graph = json.loads(pinned(evidence / "P0-05-postgres-advertised-resolved-sources" / "verification.json", GRAPH))
    flat_path = evidence / "P0-05-postgres-flat-source-notices" / "verify.py"
    flat = {"__name__": "p0_reviewed_reader", "__file__": str(flat_path)}
    exec(compile(pinned(flat_path, FLAT_READER), str(flat_path), "exec"), flat)
    indexed = {}
    verified = []
    for name, scope in SCOPES.items():
        report, archive, identity = reviewed(evidence, name, scope)
        records, expected = selected_notices(sources(report, name))
        verify_archive(archive, expected, flat["claim_output_path"])
        require(not records.keys() & indexed.keys(), "Verified source notice scopes overlap")
        indexed.update({path: {**item, "component": identity["component"]} for path, item in records.items()})
        verified.append(identity)
    rows, attachments, artifacts = coverage(graph, indexed)
    return {"source_graph_sha256": GRAPH, "candidate_owner_count": len(rows),
            "source_path_count": len({row["verified_notice_source_path"] for row in rows.values()}),
            "referenced_notice_count": len(artifacts), "owner_associations": dict(attachments), "verified_components": verified, "owners": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        print(json.dumps(collect(Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, RecursionError, tarfile.TarError, zlib.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
