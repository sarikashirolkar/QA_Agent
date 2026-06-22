from __future__ import annotations

from pathlib import Path

import yaml

from agent.models import EnvironmentConfig, FlowConfig, RunConfig


def load_config(path: str | Path) -> RunConfig:
    config_path = Path(path)
    raw = yaml.safe_load(config_path.read_text()) or {}

    environments: dict[str, EnvironmentConfig] = {}
    for name, payload in (raw.get("environments") or {}).items():
        environments[name] = EnvironmentConfig(
            name=name,
            base_url=payload["base_url"],
            login_steps=payload.get("login", []),
        )

    flows = [
        FlowConfig(
            name=item["name"],
            module=item.get("module", item["name"]),
            clone_steps=item.get("clone_steps", []),
            oracle_steps=item.get("oracle_steps", []),
            expectations=item.get("expectations", {}),
            detectors=item.get("detectors", []),
        )
        for item in raw.get("flows", [])
    ]

    return RunConfig(
        metadata=raw.get("metadata", {}),
        viewport=raw.get("viewport", {"width": 1280, "height": 960}),
        artifacts_dir=Path(raw.get("artifacts_dir", "artifacts")),
        environments=environments,
        flows=flows,
        report_defaults=raw.get("report_defaults", {}),
    )
