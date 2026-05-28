# Policy Correlation

Policies are YAML files under `policies/*.yaml`.

Use this schema:

```yaml
policies:
  - id: SEC-001
    title: Example
    agent: security
    correlate:
      required_signals: []
      required_facts: []
      missing_facts: []
    severity: high
    blocking: true
    evidence: ""
    reproduction: []
    verification: []
```

Policy matching is scoped to the changed file and, when available, the changed method symbol.

Rules:

- Required signals must be present.
- Required facts must be present.
- Missing facts must be absent in the same scope.
- Single weak signals should not generate findings.
- Critical findings require verification guidance.
