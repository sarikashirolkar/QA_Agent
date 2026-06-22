from __future__ import annotations

import argparse
from pathlib import Path

from agent.config import load_config
from agent.runner import execute_run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a deterministic browser QA audit.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Execute the QA agent.")
    run_parser.add_argument("--config", required=True, help="Path to YAML config.")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        config = load_config(Path(args.config))
        run_dir = execute_run(config)
        print(f"Run completed. Artifacts: {run_dir}")


if __name__ == "__main__":
    main()
