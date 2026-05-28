# Code Review Gate MVP Contract

The v4 MVP is frozen around one goal: convert high-value diff risks into reproducible JSON findings that can block CI.

## Non-Goals

- Deep dataflow
- Cross-service analysis
- Symbolic execution
- Autonomous patching
- Self-learning severity
- Full CodeQL-style analysis
- Complex multi-agent orchestration

## Source Of Truth

`review.json` is the source of truth. `review.md` is rendered from it and must not contain findings absent from JSON.

## Valid Finding

A valid finding must include:

- `finding_id`
- `severity`
- `blocking`
- `policy_id`
- `signals`
- `location`
- `evidence`
- `reproduction`
- `verification`

Findings are created only from matched YAML policies.
