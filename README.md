# QA Agent

`QA Agent` is a deterministic browser QA assistant for clone audits. It compares a clone against an oracle product, runs repeatable flows, captures evidence, and exports recruiter-friendly bug reports.

## What it does

- Logs into a clone and an oracle app with Playwright
- Runs configurable flows from YAML
- Captures screenshots, URLs, titles, and visible text
- Detects simple but expensive bugs:
  - broken navigation
  - missing or extra expected text
  - stale or placeholder copy
  - suspicious hard-coded timestamps and counters
  - empty-state and error-state mismatches
  - obvious visual drift via screenshot diff ratio
- Exports findings to:
  - Markdown summary
  - JSON
  - XLSX bug tracker

## Why this is useful

This is not a replacement for manual QA. It is optimized for the repetitive part of SaaS clone validation: catching simple, scalable, and embarrassing defects early, while generating clean evidence for human review.

## Quick start

1. Install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
playwright install chromium
```

2. Copy and edit the sample config:

```bash
cp examples/docusign_clone.yaml run.yaml
```

3. Run the agent:

```bash
qa-agent run --config run.yaml
```

4. Outputs land in `artifacts/<run_id>/`.

## Example outputs

- `artifacts/<run_id>/report.md`
- `artifacts/<run_id>/report.json`
- `artifacts/<run_id>/bug_tracker.xlsx`
- `artifacts/<run_id>/evidence/*.png`

## Config model

The agent uses a YAML config with:

- environments
  - `clone`
  - `oracle`
- viewport
- authentication steps
- flows
- detector settings
- metadata for report export

See [examples/docusign_clone.yaml](/Users/windsofoctober/QA_agent/examples/docusign_clone.yaml).

## Current detectors

- `url_contains`
- `title_contains`
- `text_present`
- `text_absent`
- `no_placeholder_text`
- `no_static_epochish_dates`
- `visual_diff_below`

## Design choices

- Rule-based first: deterministic and defensible for QA usage
- Config-driven: easy to adapt to other clones
- Evidence-first: every bug should have a screenshot and screen context
- Oracle comparison is optional per flow, but supported throughout

## Limits

- Does not attempt full autonomous exploration
- Visual diff is coarse and intended to surface review candidates, not replace pixel inspection
- Complex enterprise auth flows may need custom step definitions

## Suggested pitch in your summary

You can honestly position this as a side project built to automate the low-hanging but high-volume classes of clone QA defects: UI drift, broken flows, stale seeded data, and bad state handling.
