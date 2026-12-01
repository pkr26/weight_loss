#!/usr/bin/env python3
"""Refresh the interactive implementation map from its canonical planning inputs."""

from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "output/ios-implementation-map.html"
DATA_SLOT_ID = "weight-ios-map-data"
DATA_SLOT = f'<script type="application/json" id="{DATA_SLOT_ID}">'
INVALID_TEMPLATE = "The map must contain one embedded JSON payload and fit within 1 MB."


class MapDataSlots(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.positions: list[tuple[int, int]] = []

    def handle_starttag(self, tag, attrs) -> None:
        if ("id", DATA_SLOT_ID) in attrs:
            self.positions.append(self.getpos())


def read(path: str) -> str:
    return (ROOT / path).read_text()


def section(markdown: str, heading: str) -> str:
    return markdown.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]


def table_rows(markdown: str) -> list[list[str]]:
    rows = [[cell.strip() for cell in line.strip("|").split("|")]
            for line in markdown.splitlines() if line.startswith("|")]
    return [row for row in rows[1:] if not row[0].startswith("-")]


def screen_ids(label: str) -> list[str]:
    ids = []
    for match in re.finditer(r"([A-Z])(\d{2})(?:–([A-Z])?(\d{2}))?", label):
        prefix, start, end_prefix, end = match.groups()
        if end_prefix not in (prefix, None):
            raise ValueError(f"Screen range mixes groups: {label}")
        ids.extend(f"{prefix}{number:02d}" for number in range(int(start), int(end or start) + 1))
    return ids


def make_screen_map(audit: str, product: str) -> tuple[list, int]:
    names = dict(re.findall(r"^\| ([OTFPGS]\d\d) \| ([^|]+?) \|", product, re.M))
    companion_line = next(line for line in product.splitlines() if line.startswith("Watch: W01"))
    names.update((match[1], match[2].strip())
                 for match in re.finditer(r"\b([WE]\d{2})\s+([^;.]+)", companion_line))
    groups = table_rows(section(audit, "Screen ownership crosswalk"))
    mapped = {key for row in groups for key in screen_ids(row[0])}
    if set(names) != mapped:
        raise ValueError(f"Review screen coverage: {sorted(set(names) ^ mapped)}")
    return [row + [[f"{key} · {names[key]}" for key in screen_ids(row[0])]]
            for row in groups], len(names)


def make_registry(backlog: dict, security: str, quality: str) -> dict:
    descriptions = {}
    headings = re.finditer(r"^### (SEC-\d+) — ([^\n]+)\n\n(.*?)(?=^##|\Z)", security, re.S | re.M)
    for match in headings:
        identifier, title, body = match.groups()
        acceptance = next((line.removeprefix("Acceptance: ") for line in body.splitlines()
                           if line.startswith("Acceptance: ")), body.splitlines()[0])
        descriptions[identifier] = (title, acceptance)
    for match in re.finditer(r"^\| (ST-\d+) (.*?) \| .+? \| ([^|]+)\|", security, re.M):
        descriptions[match[1]] = (match[2], match[3].strip())
    for match in re.finditer(r"^\| (Q-[A-Z0-9-]+) \| ([^|]+)\|", quality, re.M):
        descriptions[match[1]] = (match[2].strip(), "")
    registry = {}
    for group in ("qa_cases", "security_controls", "security_cases"):
        for entry in backlog["verification_registry"][group]:
            key = entry["id"]
            title, body = descriptions[key]
            registry[key] = dict(title=title, body=body, state=entry["state"],
                                 contributors=entry["contributing_work_packages"],
                                 final=entry["final_review_package"], role=entry["review_role"])
    return registry


def build_data() -> dict:
    audit = read("docs/implementation-map.md")
    product = read("docs/product-and-design.md")
    security = read("docs/security-and-privacy.md")
    backlog = json.loads(read("docs/backlog.json"))
    status = json.loads(read("docs/status.json"))
    screens, screen_count = make_screen_map(audit, product)
    phase_map = {row[0]: row[1:] for row in table_rows(section(audit, "Phase to screen, system and evidence"))}
    journeys = {row[0]: row[1:] for row in table_rows(section(audit, "Representative user journeys"))}
    phase_states = {phase["phase_id"]: phase["state"] for phase in status["phase_gates"]}
    phases = []
    for phase in backlog["phases"]:
        key = phase["id"]
        surfaces, system, evidence = phase_map[key]
        phases.append(dict(id=key, title=phase["title"], state=phase_states[key],
                           packages=phase["work_packages"], dependencies=phase["integration_depends_on"],
                           surfaces=surfaces, system=system, evidence=evidence, journey=journeys[key]))
    packages = {
        item["id"]: dict(title=item["title"], owner=item["owner_role"], review=item["review_roles"],
                         state=item["state"], mandatory=item["mandatory"], dependencies=item["depends_on"],
                         blocker=item.get("blocker"), acceptance=item["acceptance_criteria"],
                         requirements=item["requirement_ids"], qa=item["qa_case_ids"],
                         tests=item["security_case_ids"], controls=item["security_control_ids"],
                         evidence=item["evidence"])
        for item in backlog["work_packages"]
    }
    requirements = {
        req["id"]: dict(description=req["description"], state=req["verification"]["state"])
        for req in backlog["requirements"]
    }
    registry = make_registry(backlog, security, read("docs/quality-and-testing.md"))
    gaps = [[re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cell) for cell in row]
            for row in table_rows(section(audit, "Gaps to close"))]
    summary = (f"{len(phases)} phases · {len(packages)} work packages · {screen_count} screen/surface IDs · "
               f"{status['implementation_verified_requirements']}/{len(requirements)} product requirements verified")
    return dict(summary=summary, activePhase=status["active_phase"], phases=phases, packages=packages,
                requirements=requirements, registry=registry, screens=screens, gaps=gaps,
                flows=table_rows(section(audit, "Security boundaries")),
                gates=table_rows(section(security, "Auditable capability gates")))


def main() -> None:
    data = build_data()
    serialized = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    template = read(OUTPUT)
    parser = MapDataSlots()
    parser.feed(template)
    parser.close()
    if len(parser.positions) != 1:
        raise ValueError(INVALID_TEMPLATE)
    line, column = parser.positions[0]
    offset = sum(len(row) + 1 for row in template.split("\n")[:line - 1]) + column
    if not template.startswith(DATA_SLOT, offset):
        raise ValueError(INVALID_TEMPLATE)
    content_offset = offset + len(DATA_SLOT)
    old_payload, close, tail = template[content_offset:].partition("</script>")
    fragment = f"{template[:content_offset]}{serialized}{close}{tail}"
    if not close or "<" in old_payload or len(fragment.encode()) >= 1_000_000:
        raise ValueError(INVALID_TEMPLATE)
    (ROOT / OUTPUT).write_text(fragment)
    print(f"{data['summary']} · {len(data['registry'])} QA and security registry entries")


if __name__ == "__main__":
    main()
