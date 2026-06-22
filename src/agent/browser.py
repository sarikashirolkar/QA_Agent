from __future__ import annotations

from pathlib import Path
from typing import Any

from playwright.sync_api import Page, sync_playwright

from agent.models import EnvironmentConfig, PageSnapshot
from agent.utils import slugify


def _resolve_url(base_url: str, url: str) -> str:
    if url.startswith("http://") or url.startswith("https://"):
        return url
    return f"{base_url.rstrip('/')}/{url.lstrip('/')}"


def _first_locator(page: Page, step: dict[str, Any]):
    selectors = step.get("selectors") or [step["selector"]]
    return page.locator(", ".join(selectors)).first


def _perform_step(page: Page, environment: EnvironmentConfig, login_steps: list[dict[str, Any]], step: dict[str, Any]) -> None:
    action = step["action"]
    timeout = int(step.get("timeout", 10000))
    if action == "goto":
        page.goto(
            _resolve_url(environment.base_url, step["url"]),
            wait_until=step.get("wait_until", "domcontentloaded"),
            timeout=timeout,
        )
    elif action == "fill":
        _first_locator(page, step).fill(str(step["value"]), timeout=timeout)
    elif action == "click":
        _first_locator(page, step).click(timeout=timeout)
    elif action == "press":
        _first_locator(page, step).press(step["value"], timeout=timeout)
    elif action == "wait_for_timeout":
        page.wait_for_timeout(int(step["value"]))
    elif action == "wait_for_selector":
        selectors = step.get("selectors") or [step["selector"]]
        page.wait_for_selector(", ".join(selectors), timeout=timeout)
    elif action == "login":
        for login_step in login_steps:
            _perform_step(page, environment, login_steps, login_step)
    else:
        raise ValueError(f"Unsupported step action: {action}")


def capture_snapshot(
    page: Page,
    environment: EnvironmentConfig,
    flow_name: str,
    module: str,
    steps: list[dict[str, Any]],
    evidence_dir: Path,
) -> PageSnapshot:
    for step in steps:
        _perform_step(page, environment, environment.login_steps, step)

    screenshot_path = evidence_dir / f"{slugify(flow_name)}_{environment.name}.png"
    page.screenshot(path=str(screenshot_path), full_page=True)
    visible_text = page.locator("body").inner_text(timeout=5000)
    return PageSnapshot(
        environment=environment.name,
        flow_name=flow_name,
        module=module,
        url=page.url,
        title=page.title(),
        text=visible_text,
        screenshot_path=screenshot_path,
    )


def with_browser(viewport: dict[str, int]):
    return sync_playwright().start(), viewport
