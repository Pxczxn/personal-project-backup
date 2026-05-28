from review_common import artifact_dir, parser, read_json, repo_path


def render(review):
    summary = review.get("summary", {})
    findings = review.get("findings", [])
    lines = [
        "# Code Review Gate",
        "",
        "JSON source of truth: `.ai-review/review.json`",
        "",
        "## Summary",
        "",
        f"- Total findings: {summary.get('total', 0)}",
        f"- Critical: {summary.get('critical', 0)}",
        f"- High: {summary.get('high', 0)}",
        f"- Medium: {summary.get('medium', 0)}",
        f"- Low: {summary.get('low', 0)}",
        f"- Blocking: {summary.get('blocking', 0)}",
        "",
    ]

    if not findings:
        lines.extend(["## Findings", "", "No policy-correlated findings were emitted.", ""])
        return "\n".join(lines)

    lines.extend(
        [
            "## Findings",
            "",
            "| ID | Severity | Blocking | Policy | Location | Title |",
            "|---|---|---:|---|---|---|",
        ]
    )
    for item in findings:
        loc = item.get("location", {})
        location = f"{loc.get('file', '')}:{loc.get('line', 0)}"
        if loc.get("symbol"):
            location += f" `{loc['symbol']}`"
        lines.append(
            f"| {item['finding_id']} | {item['severity']} | {str(item['blocking']).lower()} | {item['policy_id']} | {location} | {item.get('title', '')} |"
        )

    for item in findings:
        loc = item.get("location", {})
        lines.extend(
            [
                "",
                f"### {item['finding_id']}: {item.get('title', item['policy_id'])}",
                "",
                f"- Severity: `{item['severity']}`",
                f"- Blocking: `{str(item['blocking']).lower()}`",
                f"- Policy: `{item['policy_id']}`",
                f"- Signals: `{', '.join(item.get('signals', []))}`",
                f"- Location: `{loc.get('file', '')}:{loc.get('line', 0)}`",
                f"- Evidence: {item.get('evidence', '')}",
                "",
                "Reproduction:",
            ]
        )
        for step in item.get("reproduction", []):
            lines.append(f"- {step}")
        lines.append("")
        lines.append("Verification:")
        for step in item.get("verification", []):
            lines.append(f"- {step}")

    lines.append("")
    return "\n".join(lines)


def main():
    args = parser().parse_args()
    repo = repo_path(args.repo)
    review = read_json(repo, "review.json")
    path = artifact_dir(repo) / "review.md"
    path.write_text(render(review), encoding="utf-8")
    print("wrote .ai-review/review.md")


if __name__ == "__main__":
    main()
