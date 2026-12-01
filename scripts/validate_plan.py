#!/usr/bin/env python3
"""Validate the agent playbook, not the native app or its security controls."""

from __future__ import annotations

import argparse
import functools
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
ERRORS: list[str] = []


def require(condition: bool, message: str) -> None:
    if not condition:
        ERRORS.append(message)


def read_json(relative: str) -> dict:
    path = ROOT / relative
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        ERRORS.append(f"Cannot read {relative}: {exc}")
        return {}


def unique_index(items: list[dict], label: str) -> dict[str, dict]:
    result = {}
    for item in items:
        ident = item.get("id")
        require(isinstance(ident, str) and bool(ident), f"Missing {label} ID")
        require(ident not in result, f"Duplicate {label}: {ident}")
        if isinstance(ident, str):
            result[ident] = item
    return result


def require_evidence(record: dict, label: str) -> None:
    require(bool(record.get("evidence")), f"{label} claims completion without evidence")
    for item in record.get("evidence", []):
        path = item if isinstance(item, str) else item.get("path")
        require(bool(path), f"{label} has evidence without a path")
        if path:
            require((ROOT / path).is_file(), f"{label} missing evidence file: {path}")


def validate_roadmap(backlog: dict, requirements: dict, packages: dict,
                     roles: set[str]) -> dict[str, dict]:
    """Validate proposal metadata without promoting it into implementation scope."""
    roadmap = backlog.get("product_roadmap", {})
    require(isinstance(roadmap, dict) and bool(roadmap), "Missing product roadmap metadata")
    if not isinstance(roadmap, dict):
        return {}
    require(isinstance(roadmap.get("scope_policy"), str) and bool(roadmap["scope_policy"].strip()),
            "Product roadmap has no scope policy")
    definition = roadmap.get("definition")
    definition_path = ROOT / definition if isinstance(definition, str) and definition else None
    require(definition_path is not None and definition_path.is_file(),
            "Product roadmap definition file is missing")
    definition_text = definition_path.read_text() if definition_path and definition_path.is_file() else ""
    acceptance_rows = re.findall(r"^\| (R\d{2,}-A\d+) \|\s*(.+?)\s*\|$",
                                 definition_text, re.M)
    defined_acceptances = [ident for ident, _ in acceptance_rows]
    for ident, definition_body in acceptance_rows:
        require(bool(definition_body.strip(" |")), f"Empty roadmap acceptance definition: {ident}")
    require(len(defined_acceptances) == len(set(defined_acceptances)),
            "Duplicate roadmap acceptance definition")
    decision_text = (ROOT / "docs/decisions.md").read_text()
    decisions = set(re.findall(r"^\| ([DO]\d{3}) \|", decision_text, re.M))
    items = roadmap.get("items", [])
    require(isinstance(items, list) and bool(items), "Product roadmap has no items")
    if not isinstance(items, list):
        return {}
    index = unique_index(items, "roadmap item")
    acceptance_owners: dict[str, dict] = {}
    for ident, item in index.items():
        require(bool(re.fullmatch(r"R\d{2,}", ident)), f"Invalid roadmap ID: {ident}")
        require(isinstance(item.get("title"), str) and bool(item["title"].strip()),
                f"{ident} has no title")
        classification = item.get("classification")
        require(classification in {"existing_scope_upgrade", "candidate_extension"},
                f"{ident} invalid roadmap classification")
        require(item.get("priority") in {"first", "next", "later"}, f"{ident} invalid priority")
        require(item.get("state") == "specified", f"{ident} unsupported roadmap planning state")
        require(item.get("implementation_state") == "not_started",
                f"{ident} roadmap metadata cannot claim implementation")
        require(item.get("owner_role") in roles, f"{ident} invalid owner role")
        require(bool(item.get("review_roles")) and set(item.get("review_roles", [])) <= roles,
                f"{ident} invalid review roles")
        if classification == "candidate_extension":
            require(item.get("launch_required") is False,
                    f"{ident} candidate extension cannot be launch mandatory")
        elif classification == "existing_scope_upgrade":
            require(item.get("launch_required") is True,
                    f"{ident} existing scope upgrade must preserve launch coverage")
            require(bool(item.get("existing_requirement_ids")),
                    f"{ident} existing scope upgrade has no requirement references")
        for rid in item.get("existing_requirement_ids", []):
            require(rid in requirements, f"{ident} unknown roadmap requirement {rid}")
        require(bool(item.get("depends_on_work_packages")), f"{ident} has no package dependencies")
        for wid in item.get("depends_on_work_packages", []):
            require(wid in packages, f"{ident} unknown roadmap package {wid}")
        for decision in item.get("decision_ids", []):
            require(decision in decisions, f"{ident} unknown roadmap decision {decision}")
        gate = item.get("promotion_gate")
        require(isinstance(gate, str) and bool(gate.strip()), f"{ident} has no promotion gate")
        acceptances = item.get("acceptance_ids", [])
        require(bool(acceptances) and len(acceptances) == len(set(acceptances)),
                f"{ident} missing or duplicate acceptance IDs")
        for acceptance in acceptances:
            require(isinstance(acceptance, str) and
                    bool(re.fullmatch(re.escape(ident) + r"-A\d+", acceptance)),
                    f"{ident} invalid acceptance ID {acceptance}")
            require(acceptance in defined_acceptances,
                    f"{ident} acceptance definition missing: {acceptance}")
            require(acceptance not in acceptance_owners,
                    f"Roadmap acceptance has multiple owners: {acceptance}")
            acceptance_owners[acceptance] = item
    require(set(acceptance_owners) == set(defined_acceptances),
            "Roadmap acceptance definitions and metadata differ")
    for ident, item in index.items():
        if item.get("classification") == "existing_scope_upgrade":
            for rid in item.get("existing_requirement_ids", []):
                if rid in requirements:
                    require(set(item.get("acceptance_ids", [])) <=
                            set(requirements[rid].get("product_acceptance_ids", [])),
                            f"{ident}/{rid} missing reverse product acceptance coverage")
    for rid, requirement in requirements.items():
        linked = requirement.get("product_acceptance_ids", [])
        require(len(linked) == len(set(linked)), f"{rid} duplicate product acceptance IDs")
        for acceptance in linked:
            owner = acceptance_owners.get(acceptance, {})
            require(bool(owner), f"{rid} unknown product acceptance {acceptance}")
            require(owner.get("classification") == "existing_scope_upgrade" and
                    rid in owner.get("existing_requirement_ids", []),
                    f"{rid} product acceptance {acceptance} lacks matching existing-scope ownership")
    return index


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", help="Optional text report path inside the project")
    args = parser.parse_args()

    baseline = read_json("output/zero-feature-parity.json")
    backlog = read_json("docs/backlog.json")
    status = read_json("docs/status.json")
    if ERRORS:
        print("\n".join(ERRORS), file=sys.stderr)
        return 1

    source_items = [f for g in baseline["groups"] for f in g["features"]]
    source = unique_index(source_items, "baseline feature")
    requirements = unique_index(backlog["requirements"], "requirement")
    packages = unique_index(backlog["work_packages"], "work package")
    phases = unique_index(backlog["phases"], "phase")
    phase_order = {pid: index for index, pid in enumerate(phases)}
    roles = set(backlog["roles"])
    states = set(backlog["work_states"])
    parity = {k for k, v in requirements.items() if v.get("kind") == "parity"}
    improvements = {k for k, v in requirements.items() if v.get("kind") == "improvement"}
    require(parity == set(source), "Baseline and parity requirement IDs do not match exactly")
    require(backlog["scope"].get("launch_access") == "free", "Launch scope is no longer free")
    require(backlog["scope"].get("all_documented_parity_required") is True,
            "Documented full-parity scope was removed")

    all_phase_packages = []
    for pid, phase in phases.items():
        require(bool(re.fullmatch(r"P\d+", pid)), f"Invalid phase ID: {pid}")
        for dependency in phase.get("integration_depends_on", []):
            require(dependency in phases, f"{pid} unknown phase dependency {dependency}")
        all_phase_packages.extend(phase["work_packages"])
        for wid in phase["work_packages"]:
            require(wid in packages, f"{pid} references missing package {wid}")
            if wid in packages:
                require(packages[wid]["phase_id"] == pid, f"{wid} assigned to inconsistent phase")
    require(len(all_phase_packages) == len(set(all_phase_packages)),
            "A work package is listed in more than one phase")
    require(set(all_phase_packages) == set(packages), "Phase/package coverage differs")

    for wid, work in packages.items():
        require(work["phase_id"] in phases, f"{wid} has an unknown phase")
        require(wid.startswith(work["phase_id"] + "-"), f"{wid} ID/phase mismatch")
        require(work["owner_role"] in roles, f"{wid} invalid owner role")
        require(set(work["review_roles"]) <= roles, f"{wid} invalid review role")
        require(work["state"] in states, f"{wid} invalid work state")
        require(bool(work["acceptance_criteria"]), f"{wid} has no acceptance criteria")
        require(bool(work["owned_areas"]), f"{wid} has no owned areas")
        require(len(work["depends_on"]) == len(set(work["depends_on"])),
                f"{wid} duplicate dependencies")
        for dep in work["depends_on"] + work.get("optional_depends_on", []):
            require(dep in packages, f"{wid} unknown dependency {dep}")
            require(dep != wid, f"{wid} depends on itself")
        if work.get("mandatory"):
            for dep in work["depends_on"]:
                if dep in packages:
                    require(packages[dep].get("mandatory") is True,
                            f"{wid} mandatory work is blocked by optional {dep}")
                    dependency_phase = packages[dep]["phase_id"]
                    if work["phase_id"] in phase_order and dependency_phase in phase_order:
                        require(phase_order[dependency_phase] <= phase_order[work["phase_id"]],
                                f"{wid} mandatory work depends on later-phase package {dep}")
        if work["state"] in {"ready", "in_progress", "implemented", "verified"}:
            for dep in work["depends_on"]:
                if dep in packages:
                    require(packages[dep]["state"] == "verified",
                            f"{wid} state {work['state']} precedes verified dependency {dep}")
        if work["state"] == "blocked":
            require(bool(work.get("blocker")), f"{wid} blocked without a specific blocker")
        if work["state"] in {"implemented", "verified"}:
            require_evidence(work, wid)
            handoff = work.get("handoff")
            require(isinstance(handoff, str) and bool(handoff),
                    f"{wid} {work['state']} without a handoff")
            if isinstance(handoff, str) and handoff:
                require((ROOT / handoff).is_file(), f"{wid} missing handoff file: {handoff}")
        for path in work["specifications"]:
            require((ROOT / path).is_file(), f"{wid} missing specification {path}")
        for path in work["owned_areas"]:
            parts = Path(path).parts
            require(not parts or parts[0] not in {"Apps", "Packages", "Backend", "project.yml"},
                    f"{wid} production ownership must use frontend/ or backend/: {path}")
            if parts[:2] == ("frontend", "Packages"):
                require(len(parts) <= 3 or parts[3] in {"Sources", "Tests"},
                        f"{wid} SwiftPM target path omits Sources/Tests: {path}")

    def check_dag(nodes: dict, dependency_key: str, label: str, optional: bool = False) -> None:
        visiting, complete = set(), set()

        def visit(node: str) -> None:
            if node in complete or node not in nodes:
                return
            if node in visiting:
                ERRORS.append(f"Cycle in {label} at {node}")
                return
            visiting.add(node)
            deps = nodes[node].get(dependency_key, [])
            if optional:
                deps = deps + nodes[node].get("optional_depends_on", [])
            for dep in deps:
                visit(dep)
            visiting.remove(node)
            complete.add(node)

        for node in nodes:
            visit(node)

    check_dag(packages, "depends_on", "work dependencies", optional=True)
    check_dag(phases, "integration_depends_on", "phase dependencies")

    if not any("Cycle" in error for error in ERRORS):
        @functools.lru_cache(maxsize=None)
        def ancestors(wid: str) -> frozenset[str]:
            result = set(packages[wid]["depends_on"])
            for dep in list(result):
                if dep in packages:
                    result.update(ancestors(dep))
            return frozenset(result)

        required_before_release = {
            wid for wid, work in packages.items()
            if work["phase_id"] != "P10" and work.get("mandatory")
        }
        for wid, work in packages.items():
            if work["phase_id"] == "P10":
                require(required_before_release <= ancestors(wid),
                        f"{wid} can bypass mandatory prior-phase packages")

    for rid, req in requirements.items():
        require(req["priority"] in {"must", "should"}, f"{rid} invalid priority")
        require(req["primary_phase"] in phases, f"{rid} invalid primary phase")
        require(bool(req["work_packages"]), f"{rid} unassigned")
        for wid in req["work_packages"]:
            require(wid in packages, f"{rid} missing work package {wid}")
            if wid in packages:
                require(rid in packages[wid]["requirement_ids"],
                        f"{rid}/{wid} missing reverse requirement link")
        if rid in parity:
            require(req["acceptance_source"]["feature_id"] == rid,
                    f"{rid} points at a different acceptance source")
            require(bool(source[rid]["acceptance_criteria"]), f"{rid} empty source criteria")
        else:
            require(bool(req.get("acceptance_criteria")), f"{rid} empty improvement criteria")
        require(bool(req.get("qa_case_ids")), f"{rid} has no QA traceability")
        if req["verification"]["state"] == "verified":
            require_evidence(req["verification"], rid)
            for wid in req["work_packages"]:
                if wid in packages and packages[wid].get("mandatory"):
                    require(packages[wid]["state"] == "verified",
                            f"{rid} verified before package {wid}")
    for wid, work in packages.items():
        for rid in work["requirement_ids"]:
            require(rid in requirements and wid in requirements[rid]["work_packages"],
                    f"{wid}/{rid} invalid reverse requirement link")

    roadmap_items = validate_roadmap(backlog, requirements, packages, roles)

    qa_text = (ROOT / "docs/quality-and-testing.md").read_text()
    security_text = (ROOT / "docs/security-and-privacy.md").read_text()
    expected_qa_list = re.findall(r"^\| (Q-[A-Z0-9]+-\d+) \|", qa_text, re.M)
    expected_st_list = re.findall(r"^\| (ST-\d+)\b", security_text, re.M)
    expected_sec_list = re.findall(r"^### (SEC-\d{3})\b", security_text, re.M)
    expected_sets = {
        "qa_cases": set(expected_qa_list),
        "security_cases": set(expected_st_list),
        "security_controls": set(expected_sec_list),
    }
    for label, values in [("QA", expected_qa_list), ("security test", expected_st_list),
                          ("security control", expected_sec_list)]:
        require(len(values) == len(set(values)), f"Duplicate {label} definition")
    fields = {"qa_cases": "qa_case_ids", "security_cases": "security_case_ids",
              "security_controls": "security_control_ids"}
    registries = {}
    for label, expected in expected_sets.items():
        registry = unique_index(backlog["verification_registry"][label], label)
        registries[label] = registry
        require(set(registry) == expected, f"{label} registry does not match document definitions")
        assigned = {case for work in packages.values() for case in work.get(fields[label], [])}
        require(assigned == expected, f"{label} package assignments are incomplete or invalid")
        for case, entry in registry.items():
            require(entry["review_role"] in roles, f"{case} invalid review role")
            require(entry["final_review_package"] in packages, f"{case} missing final reviewer package")
            contributors = {wid for wid, work in packages.items()
                            if case in work.get(fields[label], [])}
            require(contributors == set(entry["contributing_work_packages"]),
                    f"{case} contribution links disagree")
            require(bool(contributors), f"{case} has no owner")
            if entry["state"] in {"passed", "implemented", "verified"}:
                require_evidence(entry, case)
            if entry["state"] == "not_applicable":
                require(bool(entry.get("applicability")) and bool(entry.get("reason")),
                        f"{case} skipped without a conditional applicability reason")
    for rid, req in requirements.items():
        require(set(req["qa_case_ids"]) <= expected_sets["qa_cases"],
                f"{rid} references an undefined QA case")
        if req["verification"]["state"] == "verified":
            for case in req["qa_case_ids"]:
                entry = registries["qa_cases"].get(case, {})
                require(entry.get("state") == "passed" or
                        (req["priority"] == "should" and entry.get("state") == "not_applicable"),
                        f"{rid} verified before full QA case {case}")

    gate_index = {g["phase_id"]: g for g in status["phase_gates"]}
    require(set(gate_index) == set(phases), "Status phase gates differ from backlog phases")
    for pid, gate in gate_index.items():
        required = {wid for wid in phases[pid]["work_packages"] if packages[wid]["mandatory"]}
        require(set(gate["required_work_packages"]) == required,
                f"{pid} status gate required package list differs")
        if gate["state"] == "passed":
            require(all(packages[wid]["state"] == "verified" for wid in required),
                    f"{pid} passed before required packages")
            require_evidence(gate, pid)
            require(bool(gate.get("reviewer")), f"{pid} passed without reviewer")
    verified_count = sum(r["verification"]["state"] == "verified" for r in requirements.values())
    require(status["implementation_verified_requirements"] == verified_count,
            "Status verified requirement count differs from backlog")
    claim_ids = set()
    for claim in status["active_claims"]:
        require(claim.get("work_package_id") in packages, "Claim references missing package")
        require(claim.get("task_id") not in claim_ids, "Duplicate active task claim")
        claim_ids.add(claim.get("task_id"))
        require(bool(claim.get("owner")) and bool(claim.get("paths")), "Incomplete active claim")
    for path in status["planning_artifacts"]:
        require((ROOT / path).is_file(), f"Missing planned artifact: {path}")

    expected_counts = {
        "parity_requirements": len(parity), "improvement_requirements": len(improvements),
        "total_requirements": len(requirements), "work_packages": len(packages),
        "phases": len(phases), "qa_scenarios": len(expected_sets["qa_cases"]),
        "security_scenarios": len(expected_sets["security_cases"]),
        "security_controls": len(expected_sets["security_controls"]),
        "product_roadmap_items": len(roadmap_items),
        "candidate_extensions": sum(item.get("classification") == "candidate_extension"
                                    for item in roadmap_items.values()),
        "existing_scope_upgrades": sum(item.get("classification") == "existing_scope_upgrade"
                                       for item in roadmap_items.values()),
    }
    for key, count in expected_counts.items():
        require(backlog["counts"].get(key) == count, f"Backlog count mismatch: {key}")

    documents = [
        ROOT / "README.md", ROOT / "AGENTS.md",
        ROOT / "frontend/README.md", ROOT / "backend/README.md",
        *sorted((ROOT / "docs").rglob("*.md")),
    ]
    local_links = 0
    for document in documents:
        content = document.read_text()
        require(len(re.findall(r"^```", content, re.M)) % 2 == 0,
                f"Unbalanced code fences: {document.relative_to(ROOT)}")
        require(not re.search(r"\bG(?:0|[1-9]\d*)\b", content),
                f"Ambiguous unnamespaced gate in {document.relative_to(ROOT)}")
        for case in re.findall(r"\bQ-[A-Z0-9]+-\d+\b", content):
            require(case in expected_sets["qa_cases"],
                    f"Undefined {case} in {document.relative_to(ROOT)}")
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", content):
            target = target.strip().strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or target.startswith("#"):
                continue
            path = unquote(parsed.path)
            if not path:
                continue
            destination = (document.parent / path).resolve()
            require(destination.exists(),
                    f"Broken local link in {document.relative_to(ROOT)}: {target}")
            local_links += 1

    lines = []
    if ERRORS:
        lines.append(f"FAIL: {len(ERRORS)} playbook validation issue(s)")
        lines.extend(f"- {message}" for message in ERRORS)
    else:
        lines.extend([
            "PASS: implementation playbook structure",
            f"- {len(parity)} baseline requirements and {len(improvements)} improvements mapped",
            f"- {len(packages)} work packages across {len(phases)} acyclic phases",
            f"- {len(expected_sets['qa_cases'])} QA scenarios assigned",
            f"- {len(expected_sets['security_cases'])} security scenarios and {len(expected_sets['security_controls'])} controls assigned",
            f"- {len(documents)} Markdown documents and {local_links} local links checked",
            "- Mandatory release dependency barrier and optional enhancement separation valid",
            f"- {len(roadmap_items)} roadmap items with defined acceptance and scope references checked",
            "- Implemented/verified package evidence and handoff files checked",
            f"- {verified_count} implementation requirements currently verified",
            "This validates planning structure only. Native/backend/security/clinical readiness is not established.",
        ])
    report = "\n".join(lines) + "\n"
    print(report, end="")
    if args.report:
        destination = (ROOT / args.report).resolve()
        if not destination.is_relative_to(ROOT):
            print("Report path must stay inside the project", file=sys.stderr)
            return 1
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(report)
    return 1 if ERRORS else 0


if __name__ == "__main__":
    raise SystemExit(main())
