# 代码审查 / Code Review Gate

A deterministic, signal-first code review gate for code diffs.

This project is a Codex Skill plus a small local Python runtime. It consumes `git diff`, extracts lightweight risk signals, correlates YAML policies, emits strict JSON findings, renders Markdown from JSON, and enforces CI blocking rules.

## What It Is

```text
git diff
  -> lightweight scan
  -> cheap signals
  -> YAML policy correlation
  -> review.json
  -> review.md
  -> ci_result.json
```

This is not a general AI reviewer. It is a deterministic review pipeline designed to stay low-noise, explainable, and CI-friendly.

## MVP Freeze Rules

This project intentionally does not implement:

- deep dataflow analysis
- cross-service graph
- symbolic execution
- AI self-learning severity
- autonomous patching
- distributed runtime architecture
- CodeQL-level analysis
- complex multi-agent orchestration

## Signals

Phase 1 emits only these cheap signals:

- `transactional_async_boundary`
- `request_userid_trust`
- `redis_lock_without_finally`
- `mq_listener_without_idempotency`
- `sql_loop_detected`

No signal means no finding. No policy match means no finding.

## Install

```bash
python -m pip install -r requirements.txt
```

## Usage

Run from any git repository:

```bash
python /path/to/code-review-gate/scripts/run_review.py --repo .
```

The pipeline writes artifacts under the reviewed repository:

```text
.ai-review/diff_context.json
.ai-review/code_scan.json
.ai-review/signals.json
.ai-review/policy_results.json
.ai-review/review.json
.ai-review/review.md
.ai-review/ci_result.json
```

`review.json` is the source of truth. `review.md` is only a rendered human-readable report.

## CI Behavior

The default gate fails when:

- any `critical` finding exists
- any `high` finding has `blocking: true`

## GitHub Actions Example

```yaml
name: code-review-gate

on:
  pull_request:

jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.11"
      - run: python -m pip install -r requirements.txt
      - run: python scripts/run_review.py --repo .
```

## Codex Skill

The Skill entrypoint is `SKILL.md`. The UI metadata is in `agents/openai.yaml`.

## Extension Roadmap

The core pipeline should stay the same as new scanners and policies are added:

```text
diff collector
  -> lightweight scan
  -> cheap signals
  -> YAML policies
  -> JSON findings
  -> Markdown report
  -> CI gate
```

Possible future extensions:

- framework route parameter risks
- ORM or SQL calls in loops
- unsafe subprocess or command execution
- async/concurrency boundary risks
- destructive migrations or unbounded updates/deletes

## License

MIT
