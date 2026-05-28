# CI Gate

Default gate:

- Fail on any `critical` finding.
- Fail on any `high` finding where `blocking` is `true`.

The gate writes `.ai-review/ci_result.json`.

Protected branch pipelines should not use `--allow-blocking-high`.
