from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class EnvironmentConfig:
    name: str
    base_url: str
    login_steps: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class FlowConfig:
    name: str
    module: str
    clone_steps: list[dict[str, Any]] = field(default_factory=list)
    oracle_steps: list[dict[str, Any]] = field(default_factory=list)
    expectations: dict[str, dict[str, Any]] = field(default_factory=dict)
    detectors: list[dict[str, Any]] = field(default_factory=list)


@dataclass(slots=True)
class RunConfig:
    metadata: dict[str, Any]
    viewport: dict[str, int]
    artifacts_dir: Path
    environments: dict[str, EnvironmentConfig]
    flows: list[FlowConfig]
    report_defaults: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PageSnapshot:
    environment: str
    flow_name: str
    module: str
    url: str
    title: str
    text: str
    screenshot_path: Path


@dataclass(slots=True)
class Finding:
    bug_id: str
    title: str
    category: str
    severity: str
    module: str
    steps_to_reproduce: str
    expected_behavior: str
    actual_behavior: str
    evidence: str
    browser_os: str
    viewport: str
    reproducibility: str
    date_found: str
    notes: str = ""


@dataclass(slots=True)
class FlowResult:
    flow: FlowConfig
    clone_snapshot: PageSnapshot | None = None
    oracle_snapshot: PageSnapshot | None = None
    findings: list[Finding] = field(default_factory=list)
