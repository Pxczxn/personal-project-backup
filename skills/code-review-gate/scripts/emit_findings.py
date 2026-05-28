from collections import Counter

from review_common import parser, read_json, repo_path, write_json


PREFIX = {
    "security": "SEC",
    "concurrency": "CONC",
    "performance": "PERF",
    "data-consistency": "DATA",
    "policy": "POL",
}


def emit(repo):
    policy_payload = read_json(repo, "policy_results.json")
    findings = []
    counters = Counter()

    for result in policy_payload.get("policy_results", []):
        agent = result.get("agent", "policy")
        prefix = PREFIX.get(agent, agent[:4].upper())
        counters[prefix] += 1
        findings.append(
            {
                "finding_id": f"{prefix}-{counters[prefix]:03d}",
                "severity": result.get("severity", "medium"),
                "blocking": bool(result.get("blocking", False)),
                "signals": result.get("matched_signals", []),
                "policy_id": result["policy_id"],
                "title": result.get("title", result["policy_id"]),
                "agent": agent,
                "confidence": result.get("confidence", "possible"),
                "location": result.get("location", {}),
                "evidence": result.get("evidence", ""),
                "reproduction": result.get("reproduction", []),
                "verification": result.get("verification", []),
            }
        )

    summary = Counter(item["severity"] for item in findings)
    blocking = [item for item in findings if item.get("blocking")]
    return {
        "schema_version": 1,
        "review_id": "local-diff-review",
        "source_of_truth": True,
        "summary": {
            "critical": summary.get("critical", 0),
            "high": summary.get("high", 0),
            "medium": summary.get("medium", 0),
            "low": summary.get("low", 0),
            "blocking": len(blocking),
            "total": len(findings),
        },
        "findings": findings,
    }


def main():
    args = parser().parse_args()
    repo = repo_path(args.repo)
    payload = emit(repo)
    write_json(repo, "review.json", payload)
    print(f"wrote .ai-review/review.json ({payload['summary']['total']} findings)")


if __name__ == "__main__":
    main()
