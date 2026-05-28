# Cheap Signals

Only these signal types are allowed in Phase 1:

- `transactional_async_boundary`
- `request_userid_trust`
- `redis_lock_without_finally`
- `mq_listener_without_idempotency`
- `sql_loop_detected`

Signals are not findings. Policies correlate signals with cheap scanner facts to create findings.

Confidence values:

- `deterministic`: directly observed from syntax or markers
- `likely`: strong local heuristic
- `possible`: weak local heuristic; should not block by itself
