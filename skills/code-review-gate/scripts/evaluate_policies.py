from collections import defaultdict
from pathlib import Path

import yaml

from review_common import parser, read_json, repo_path, skill_root, write_json


CONFIDENCE_RANK = {"possible": 1, "likely": 2, "deterministic": 3}


def load_policies():
    policies = []
    for path in sorted((skill_root() / "policies").glob("*.yaml")):
        payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for policy in payload.get("policies", []):
            if policy.get("enabled", True):
                policy["_source"] = str(path.name)
                policies.append(policy)
    return policies


def collect_facts(scan):
    facts = defaultdict(lambda: defaultdict(set))
    locations = defaultdict(lambda: defaultdict(dict))
    for file_scan in scan.get("files", []):
        file_path = file_scan["file"]
        for fact in file_scan.get("facts", []):
            symbol = fact.get("symbol") or ""
            facts[file_path][symbol].add(fact["type"])
            locations[file_path][symbol] = {
                "file": file_path,
                "line": fact.get("line", 0),
                "symbol": symbol,
            }
        for method in file_scan.get("changed_methods", []):
            symbol = method.get("name") or ""
            for fact in method.get("facts", []):
                facts[file_path][symbol].add(fact)
                locations[file_path][symbol] = {
                    "file": file_path,
                    "line": method.get("line", 0),
                    "symbol": symbol,
                }
    return facts, locations


def signal_scope(signal):
    return signal["file"], signal.get("symbol") or ""


def scope_signals(signals):
    scoped = defaultdict(list)
    for item in signals:
        scoped[signal_scope(item)].append(item)
    return scoped


def confidence(signals):
    if not signals:
        return "possible"
    min_rank = min(CONFIDENCE_RANK.get(item.get("confidence", "possible"), 1) for item in signals)
    for name, rank in CONFIDENCE_RANK.items():
        if rank == min_rank:
            return name
    return "possible"


def evaluate(repo):
    scan = read_json(repo, "code_scan.json")
    signal_payload = read_json(repo, "signals.json")
    policies = load_policies()
    fact_map, location_map = collect_facts(scan)
    scoped_signals = scope_signals(signal_payload.get("signals", []))
    results = []

    for policy in policies:
        correlate = policy.get("correlate", {})
        required_signals = set(correlate.get("required_signals", []))
        required_facts = set(correlate.get("required_facts", []))
        missing_facts = set(correlate.get("missing_facts", []))

        for scope, scope_signal_items in scoped_signals.items():
            file_path, symbol = scope
            signal_types = {item["type"] for item in scope_signal_items}
            matched_signals = [item for item in scope_signal_items if item["type"] in required_signals]
            facts = fact_map[file_path][symbol]
            required_present = required_signals.issubset(signal_types) and required_facts.issubset(facts)
            missing_confirmed = not (missing_facts & facts)

            if required_present and missing_confirmed:
                location = location_map[file_path].get(
                    symbol,
                    {
                        "file": file_path,
                        "line": min((item["line"] for item in matched_signals), default=0),
                        "symbol": symbol,
                    },
                )
                results.append(
                    {
                        "policy_id": policy["id"],
                        "title": policy.get("title", policy["id"]),
                        "agent": policy.get("agent", "policy"),
                        "matched": True,
                        "severity": policy.get("severity", "medium"),
                        "blocking": bool(policy.get("blocking", False)),
                        "confidence": confidence(matched_signals),
                        "location": location,
                        "matched_signals": [item["signal_id"] for item in matched_signals],
                        "required_signals": sorted(required_signals),
                        "required_facts": sorted(required_facts),
                        "missing_facts": sorted(missing_facts),
                        "evidence": policy.get("evidence", ""),
                        "reproduction": policy.get("reproduction", []),
                        "verification": policy.get("verification", []),
                    }
                )

    return {"schema_version": 1, "policy_results": results}


def main():
    args = parser().parse_args()
    repo = repo_path(args.repo)
    payload = evaluate(repo)
    write_json(repo, "policy_results.json", payload)
    print(f"wrote .ai-review/policy_results.json ({len(payload['policy_results'])} matches)")


if __name__ == "__main__":
    main()
