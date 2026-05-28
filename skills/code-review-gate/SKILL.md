---
name: code-review-gate
description: Deterministic, signal-first code review gate for code diffs. Use when reviewing PRs, git diffs, backend changes, security-sensitive changes, data consistency risks, concurrency risks, performance risks, or CI merge gates. The skill collects git diff context, extracts lightweight risk signals, correlates YAML policies, emits strict JSON findings, renders Markdown from JSON, and enforces simple CI blocking rules.
---

# 代码审查

This skill implements Code Review Gate v4, MVP Freeze Version. It is a deterministic signal -> policy -> JSON finding -> CI gate pipeline, not a general AI reviewer.

## Hard Freeze

Do not add deep dataflow, cross-service graph, symbolic execution, AI self-learning severity, autonomous patching, distributed runtime architecture, CodeQL-level analysis, or complex multi-agent orchestration.

Only add behavior that improves signal quality, reduces noise, or improves verification reliability without multiplying complexity.

## Required Pipeline

Run the pipeline in this exact order from the target repository root:

```bash
python /path/to/code-review-gate/scripts/collect_diff.py --repo .
python /path/to/code-review-gate/scripts/scan_java_light.py --repo .
python /path/to/code-review-gate/scripts/extract_signals.py --repo .
python /path/to/code-review-gate/scripts/evaluate_policies.py --repo .
python /path/to/code-review-gate/scripts/emit_findings.py --repo .
python /path/to/code-review-gate/scripts/render_markdown.py --repo .
python /path/to/code-review-gate/scripts/ci_gate.py --repo .
```

Convenience wrapper:

```bash
python /path/to/code-review-gate/scripts/run_review.py --repo .
```

## Output Contract

The system writes all artifacts under `.ai-review/` in the reviewed repository:

- `diff_context.json`
- `code_scan.json`
- `signals.json`
- `policy_results.json`
- `review.json` as the source of truth
- `review.md` rendered only from `review.json`
- `ci_result.json`

If `review.json`, `review.md`, or `ci_result.json` is missing, the run is invalid.

## Review Rules

- Diff-first always.
- Extract cheap signals before policy evaluation.
- Generate only these MVP signal types:
  - `transactional_async_boundary`
  - `request_userid_trust`
  - `redis_lock_without_finally`
  - `mq_listener_without_idempotency`
  - `sql_loop_detected`
- No signal means no finding.
- No policy match means no finding.
- A single weak signal must not become a finding by itself.
- High and critical findings require concrete evidence and verification guidance.
- Critical findings must include verification guidance.
- Markdown is a pure derivative of JSON; add no new review logic there.

## Runtime Shape

The MVP uses local Python scripts, JSON/JSONL-style artifacts, and YAML policies. It intentionally avoids compiler-grade analysis. The runtime is intentionally small: scan changed code, emit cheap signals, correlate policies, and produce JSON findings.

## Policy Files

Policies live in `policies/*.yaml`. The MVP policy correlation fields are:

```yaml
id: SEC-001
title: Request user identity must not drive tenant resource access
agent: security
correlate:
  required_signals:
    - request_userid_trust
  required_facts:
    - tenant_resource_query
  missing_facts:
    - ownership_check_detected
severity: high
blocking: true
```

`required_signals` must match emitted cheap signals. `required_facts` and `missing_facts` come from `code_scan.json`; they are cheap scanner observations, not findings.

## CI Gate

The default CI gate fails when:

- any critical finding exists
- any high finding with `blocking: true` exists

Use `--allow-blocking-high` only for local exploration, not protected branch gates.
