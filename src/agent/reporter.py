from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from openpyxl import Workbook

from agent.models import Finding, RunConfig


HEADERS = [
    "Bug ID",
    "Title",
    "Category",
    "Severity",
    "Module / Screen",
    "Steps to Reproduce",
    "Expected Behavior",
    "Actual Behavior",
    "Evidence (screenshot / video link)",
    "Browser + OS",
    "Viewport",
    "Reproducibility",
    "Date Found",
    "Notes / Hypothesis",
]


def write_json(path: Path, findings: list[Finding]) -> None:
    path.write_text(json.dumps([asdict(finding) for finding in findings], indent=2))


def write_markdown(path: Path, config: RunConfig, findings: list[Finding]) -> None:
    lines = [
        f"# {config.metadata.get('project_name', 'QA Agent Report')}",
        "",
        f"Total findings: **{len(findings)}**",
        "",
    ]
    for finding in findings:
        lines.extend(
            [
                f"## {finding.bug_id} - {finding.title}",
                f"- Severity: `{finding.severity}`",
                f"- Category: `{finding.category}`",
                f"- Module: `{finding.module}`",
                f"- Expected: {finding.expected_behavior}",
                f"- Actual: {finding.actual_behavior}",
                f"- Evidence: `{finding.evidence}`",
                f"- Notes: {finding.notes or 'None'}",
                "",
            ]
        )
    path.write_text("\n".join(lines))


def write_xlsx(path: Path, findings: list[Finding]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Bug Tracker"
    sheet.append(HEADERS)
    for finding in findings:
        sheet.append(
            [
                finding.bug_id,
                finding.title,
                finding.category,
                finding.severity,
                finding.module,
                finding.steps_to_reproduce,
                finding.expected_behavior,
                finding.actual_behavior,
                finding.evidence,
                finding.browser_os,
                finding.viewport,
                finding.reproducibility,
                finding.date_found,
                finding.notes,
            ]
        )
    workbook.save(path)
