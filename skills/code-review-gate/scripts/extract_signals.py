from review_common import parser, read_json, repo_path, write_json


ALLOWED_SIGNAL_TYPES = {
    "transactional_async_boundary",
    "request_userid_trust",
    "redis_lock_without_finally",
    "mq_listener_without_idempotency",
    "sql_loop_detected",
}


REQUEST_USER_MARKERS = ["userId", "user_id", "uid", "accountId", "account_id", "ownerId", "owner_id"]
REQUEST_PARAM_MARKERS = ["@RequestParam", "@PathVariable", "@RequestBody", "HttpServletRequest"]
REDIS_LOCK_MARKERS = [".lock(", "tryLock(", "RLock", "setIfAbsent", "SETNX"]
SQL_CALL_MARKERS = ["mapper.", "repository.", "Mapper.", "Repository.", "select", "selectList", "selectById"]
LOOP_MARKERS = ["for (", "for(", ".forEach(", "while ("]


def signal(signal_id, signal_type, file_path, line, confidence, symbol=None, evidence=None):
    if signal_type not in ALLOWED_SIGNAL_TYPES:
        raise ValueError(f"Unsupported signal type: {signal_type}")
    payload = {
        "signal_id": signal_id,
        "type": signal_type,
        "file": file_path,
        "line": int(line or 0),
        "confidence": confidence,
    }
    if symbol:
        payload["symbol"] = symbol
    if evidence:
        payload["evidence"] = evidence
    return payload


def has_any(text, markers):
    return any(marker in text for marker in markers)


def extract_from_java(file_scan, next_id):
    signals = []
    file_path = file_scan["file"]
    markers = file_scan.get("markers", {})

    for method in file_scan.get("changed_methods", []):
        body = method.get("body", "")
        params = method.get("params", "")
        annotations = set(method.get("annotations", []))
        method_line = method.get("line", 0)
        symbol = method.get("name")
        facts = set(method.get("facts", []))

        if ("Transactional" in annotations or markers.get("transactional")) and ("Async" in annotations or "@Async" in body):
            signals.append(
                signal(
                    f"SIG-{next_id:04d}",
                    "transactional_async_boundary",
                    file_path,
                    method_line,
                    "deterministic",
                    symbol,
                    "Changed scope contains both transactional and async markers.",
                )
            )
            next_id += 1

        if markers.get("controller") and has_any(params + "\n" + body, REQUEST_USER_MARKERS) and has_any(params + "\n" + body, REQUEST_PARAM_MARKERS):
            signals.append(
                signal(
                    f"SIG-{next_id:04d}",
                    "request_userid_trust",
                    file_path,
                    method_line,
                    "likely",
                    symbol,
                    "Changed controller scope accepts request user identity markers.",
                )
            )
            next_id += 1

        if markers.get("redis") and has_any(body, REDIS_LOCK_MARKERS) and "finally_detected" not in facts:
            signals.append(
                signal(
                    f"SIG-{next_id:04d}",
                    "redis_lock_without_finally",
                    file_path,
                    method_line,
                    "likely",
                    symbol,
                    "Changed Redis lock scope has no local finally marker.",
                )
            )
            next_id += 1

        if (markers.get("mq") or annotations & {"KafkaListener", "RabbitListener", "RocketMQMessageListener", "JmsListener"}) and "idempotency_marker_detected" not in facts:
            signals.append(
                signal(
                    f"SIG-{next_id:04d}",
                    "mq_listener_without_idempotency",
                    file_path,
                    method_line,
                    "likely",
                    symbol,
                    "Changed MQ listener scope has no local idempotency marker.",
                )
            )
            next_id += 1

        if has_any(body, LOOP_MARKERS) and has_any(body, SQL_CALL_MARKERS):
            signals.append(
                signal(
                    f"SIG-{next_id:04d}",
                    "sql_loop_detected",
                    file_path,
                    method_line,
                    "likely",
                    symbol,
                    "Changed loop body appears to call mapper/repository SQL access.",
                )
            )
            next_id += 1

    return signals, next_id


def extract(repo):
    scan = read_json(repo, "code_scan.json")
    signals = []
    next_id = 1
    for file_scan in scan.get("files", []):
        if file_scan.get("language") == "java":
            found, next_id = extract_from_java(file_scan, next_id)
            signals.extend(found)
    return {"schema_version": 1, "signals": signals}


def main():
    args = parser().parse_args()
    repo = repo_path(args.repo)
    payload = extract(repo)
    write_json(repo, "signals.json", payload)
    print(f"wrote .ai-review/signals.json ({len(payload['signals'])} signals)")


if __name__ == "__main__":
    main()
