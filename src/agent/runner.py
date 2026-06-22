from __future__ import annotations

from pathlib import Path

from playwright.sync_api import Error, sync_playwright

from agent.detectors import evaluate_flow
from agent.models import FlowResult, RunConfig
from agent.browser import capture_snapshot
from agent.reporter import write_json, write_markdown, write_xlsx
from agent.utils import ensure_dir, run_id


def execute_run(config: RunConfig) -> Path:
    current_run_dir = ensure_dir(config.artifacts_dir / run_id())
    evidence_dir = ensure_dir(current_run_dir / "evidence")
    findings = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            clone_page = browser.new_page(viewport=config.viewport)
            oracle_page = browser.new_page(viewport=config.viewport)
            clone_page.set_default_timeout(10000)
            oracle_page.set_default_timeout(10000)
            clone_page.set_default_navigation_timeout(10000)
            oracle_page.set_default_navigation_timeout(10000)

            for flow in config.flows:
                result = FlowResult(flow=flow)
                clone_env = config.environments["clone"]
                oracle_env = config.environments.get("oracle")

                try:
                    result.clone_snapshot = capture_snapshot(
                        page=clone_page,
                        environment=clone_env,
                        flow_name=flow.name,
                        module=flow.module,
                        steps=flow.clone_steps,
                        evidence_dir=evidence_dir,
                    )
                except Error as exc:
                    findings.append(
                        evaluate_navigation_failure(config, flow.name, flow.module, "clone", exc, evidence_dir)
                    )

                if oracle_env and flow.oracle_steps:
                    try:
                        result.oracle_snapshot = capture_snapshot(
                            page=oracle_page,
                            environment=oracle_env,
                            flow_name=flow.name,
                            module=flow.module,
                            steps=flow.oracle_steps,
                            evidence_dir=evidence_dir,
                        )
                    except Error as exc:
                        findings.append(
                            evaluate_navigation_failure(config, flow.name, flow.module, "oracle", exc, evidence_dir)
                        )

                findings.extend(evaluate_flow(config, result))
        finally:
            browser.close()

    write_json(current_run_dir / "report.json", findings)
    write_markdown(current_run_dir / "report.md", config, findings)
    write_xlsx(current_run_dir / "bug_tracker.xlsx", findings)
    return current_run_dir


def evaluate_navigation_failure(config: RunConfig, flow_name: str, module: str, environment: str, exc: Exception, evidence_dir: Path):
    from agent.models import Finding
    from agent.utils import slugify, utc_date

    return Finding(
        bug_id=f"{slugify(flow_name).upper()}-{environment.upper()}-NAV",
        title=f"{environment} flow failed to execute",
        category="Functional",
        severity="P1",
        module=module,
        steps_to_reproduce=f"Run flow `{flow_name}` in `{environment}`.",
        expected_behavior="Configured flow should complete without automation failure.",
        actual_behavior=str(exc),
        evidence=str(evidence_dir),
        browser_os=config.metadata.get("browser_os", "Chrome"),
        viewport=config.report_defaults.get("viewport", f"{config.viewport['width']}x{config.viewport['height']}"),
        reproducibility=config.report_defaults.get("reproducibility", "Always"),
        date_found=utc_date(),
        notes="This may indicate a broken selector, changed DOM, or broken navigation state.",
    )
