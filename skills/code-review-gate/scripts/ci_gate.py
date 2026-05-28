import argparse

from review_common import parser, read_json, repo_path, write_json


def evaluate(review, allow_blocking_high=False):
    findings = review.get("findings", [])
    critical = [item for item in findings if item.get("severity") == "critical"]
    blocking_high = [
        item
        for item in findings
        if item.get("severity") == "high" and item.get("blocking") and not allow_blocking_high
    ]
    passed = not critical and not blocking_high
    reasons = []
    if critical:
        reasons.append(f"{len(critical)} critical finding(s)")
    if blocking_high:
        reasons.append(f"{len(blocking_high)} blocking high finding(s)")
    return {
        "schema_version": 1,
        "passed": passed,
        "decision": "pass" if passed else "fail",
        "reasons": reasons,
        "blocking_findings": [item["finding_id"] for item in critical + blocking_high],
    }


def main():
    arg_parser = parser()
    arg_parser.add_argument("--allow-blocking-high", action="store_true")
    args = arg_parser.parse_args()
    repo = repo_path(args.repo)
    review = read_json(repo, "review.json")
    payload = evaluate(review, args.allow_blocking_high)
    write_json(repo, "ci_result.json", payload)
    print(f"wrote .ai-review/ci_result.json ({payload['decision']})")
    raise SystemExit(0 if payload["passed"] else 1)


if __name__ == "__main__":
    main()
