import subprocess
import sys
from pathlib import Path

from review_common import parser, repo_path


STAGES = [
    "collect_diff.py",
    "scan_java_light.py",
    "extract_signals.py",
    "evaluate_policies.py",
    "emit_findings.py",
    "render_markdown.py",
    "ci_gate.py",
]


def main():
    args = parser().parse_args()
    repo = repo_path(args.repo)
    script_dir = Path(__file__).resolve().parent
    for stage in STAGES:
        command = [sys.executable, str(script_dir / stage), "--repo", str(repo)]
        if args.base and stage == "collect_diff.py":
            command.extend(["--base", args.base])
        result = subprocess.run(command)
        if result.returncode != 0:
            raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
