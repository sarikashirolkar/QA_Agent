from __future__ import annotations

import re
from pathlib import Path

from PIL import Image, ImageChops

from agent.models import Finding, FlowConfig, FlowResult, PageSnapshot, RunConfig
from agent.utils import slugify, utc_date

PLACEHOLDER_PATTERNS = [
    "lorem ipsum",
    "placeholder",
    "sample text",
    "dummy",
    "test user",
]

DATE_PATTERNS = [
    r"\b1970\b",
    r"\bjan 1, 1970\b",
    r"\b00:00\b",
]


def _contains_all(target: str, values: list[str]) -> bool:
    haystack = target.lower()
    return all(value.lower() in haystack for value in values)


def _make_finding(
    config: RunConfig,
    flow: FlowConfig,
    title: str,
    category: str,
    severity: str,
    expected: str,
    actual: str,
    evidence: str,
    notes: str = "",
) -> Finding:
    return Finding(
        bug_id=f"{slugify(flow.name).upper()}-{slugify(title).upper()[:24]}",
        title=title,
        category=category,
        severity=severity,
        module=flow.module,
        steps_to_reproduce=f"Run flow `{flow.name}` in the clone environment and observe the resulting screen.",
        expected_behavior=expected,
        actual_behavior=actual,
        evidence=evidence,
        browser_os=config.metadata.get("browser_os", "Chrome"),
        viewport=config.report_defaults.get("viewport", f"{config.viewport['width']}x{config.viewport['height']}"),
        reproducibility=config.report_defaults.get("reproducibility", "Always"),
        date_found=utc_date(),
        notes=notes,
    )


def _check_expectations(
    config: RunConfig,
    flow: FlowConfig,
    snapshot: PageSnapshot,
    expectations: dict,
) -> list[Finding]:
    findings: list[Finding] = []
    if values := expectations.get("url_contains"):
        if not _contains_all(snapshot.url, values):
            findings.append(
                _make_finding(
                    config,
                    flow,
                    f"{snapshot.environment} URL mismatch",
                    "Functional",
                    "P2",
                    f"URL should include: {', '.join(values)}.",
                    f"Observed URL: {snapshot.url}",
                    str(snapshot.screenshot_path),
                )
            )
    if values := expectations.get("title_contains"):
        if values and not _contains_all(snapshot.title, values):
            findings.append(
                _make_finding(
                    config,
                    flow,
                    f"{snapshot.environment} title mismatch",
                    "Functional",
                    "P3",
                    f"Page title should include: {', '.join(values)}.",
                    f"Observed title: {snapshot.title}",
                    str(snapshot.screenshot_path),
                )
            )
    if values := expectations.get("text_present"):
        missing = [value for value in values if value.lower() not in snapshot.text.lower()]
        if missing:
            findings.append(
                _make_finding(
                    config,
                    flow,
                    f"{snapshot.environment} missing expected copy",
                    "Content",
                    "P2",
                    f"Screen should visibly contain: {', '.join(values)}.",
                    f"Missing text: {', '.join(missing)}.",
                    str(snapshot.screenshot_path),
                )
            )
    if values := expectations.get("text_absent"):
        present = [value for value in values if value.lower() in snapshot.text.lower()]
        if present:
            findings.append(
                _make_finding(
                    config,
                    flow,
                    f"{snapshot.environment} unexpected copy present",
                    "Content",
                    "P3",
                    f"Screen should not contain: {', '.join(values)}.",
                    f"Unexpected text found: {', '.join(present)}.",
                    str(snapshot.screenshot_path),
                )
            )
    if expectations.get("no_placeholder_text"):
        present = [value for value in PLACEHOLDER_PATTERNS if value in snapshot.text.lower()]
        if present:
            findings.append(
                _make_finding(
                    config,
                    flow,
                    f"{snapshot.environment} placeholder text visible",
                    "Hard-coded / Stale Data",
                    "P2",
                    "Production-like screens should not expose placeholder or dummy text.",
                    f"Detected placeholder-like text: {', '.join(present)}.",
                    str(snapshot.screenshot_path),
                )
            )
    return findings


def _visual_diff_ratio(left_path: Path, right_path: Path) -> float:
    left = Image.open(left_path).convert("RGB")
    right = Image.open(right_path).convert("RGB")
    if left.size != right.size:
        right = right.resize(left.size)
    diff = ImageChops.difference(left, right)
    histogram = diff.histogram()
    total = sum(histogram)
    non_zero = total - histogram[0]
    max_possible = left.size[0] * left.size[1] * 3 * 255
    return non_zero / max_possible if max_possible else 0.0


def evaluate_flow(config: RunConfig, result: FlowResult) -> list[Finding]:
    findings: list[Finding] = []
    clone_expectations = result.flow.expectations.get("clone", {})
    oracle_expectations = result.flow.expectations.get("oracle", {})

    if result.clone_snapshot:
        findings.extend(_check_expectations(config, result.flow, result.clone_snapshot, clone_expectations))
    if result.oracle_snapshot:
        findings.extend(_check_expectations(config, result.flow, result.oracle_snapshot, oracle_expectations))

    for detector in result.flow.detectors:
        detector_type = detector["type"]
        if detector_type == "text_present" and result.clone_snapshot:
            values = detector.get("values", [])
            missing = [value for value in values if value.lower() not in result.clone_snapshot.text.lower()]
            if missing:
                findings.append(
                    _make_finding(
                        config,
                        result.flow,
                        "Clone missing expected visible text",
                        "Functional",
                        "P2",
                        f"Clone should show: {', '.join(values)}.",
                        f"Missing from clone: {', '.join(missing)}.",
                        str(result.clone_snapshot.screenshot_path),
                    )
                )
        elif detector_type == "no_static_epochish_dates" and result.clone_snapshot:
            matches = [pattern for pattern in DATE_PATTERNS if re.search(pattern, result.clone_snapshot.text.lower())]
            if matches:
                findings.append(
                    _make_finding(
                        config,
                        result.flow,
                        "Clone shows suspicious static timestamp",
                        "Hard-coded / Stale Data",
                        "P3",
                        "Seeded data should look realistic and not expose epoch-style placeholders.",
                        "Detected suspicious timestamp/date patterns in visible copy.",
                        str(result.clone_snapshot.screenshot_path),
                    )
                )
        elif detector_type == "visual_diff_below" and result.clone_snapshot and result.oracle_snapshot:
            ratio = _visual_diff_ratio(result.clone_snapshot.screenshot_path, result.oracle_snapshot.screenshot_path)
            threshold = float(detector.get("threshold", 0.25))
            if ratio > threshold:
                findings.append(
                    _make_finding(
                        config,
                        result.flow,
                        "Clone visually diverges from oracle",
                        "UI / Visual",
                        "P2",
                        f"Clone should remain visually close to the oracle. Expected diff ratio <= {threshold:.2f}.",
                        f"Observed screenshot diff ratio: {ratio:.2f}.",
                        str(result.clone_snapshot.screenshot_path),
                        notes=f"Oracle evidence: {result.oracle_snapshot.screenshot_path}",
                    )
                )

    return findings
