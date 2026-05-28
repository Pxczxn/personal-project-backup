import argparse
import json
import os
import re
import subprocess
from pathlib import Path


ARTIFACT_DIR = ".ai-review"


def repo_path(value):
    return Path(value).resolve()


def skill_root():
    return Path(__file__).resolve().parents[1]


def artifact_dir(repo):
    path = repo / ARTIFACT_DIR
    path.mkdir(parents=True, exist_ok=True)
    return path


def read_json(repo, name, default=None):
    path = artifact_dir(repo) / name
    if not path.exists():
        if default is not None:
            return default
        raise FileNotFoundError(f"Missing artifact: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(repo, name, payload):
    path = artifact_dir(repo) / name
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def run_git(repo, args, allow_fail=False):
    result = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0 and not allow_fail:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def relpath(repo, path):
    return os.path.relpath(Path(path).resolve(), repo).replace("\\", "/")


def is_java_file(path):
    return path.endswith(".java")


def is_mapper_xml(path):
    return path.endswith(".xml") and ("mapper" in path.lower() or "Mapper" in path)


def line_in_ranges(line, ranges):
    return any(item["start"] <= line <= item["end"] for item in ranges)


def nearby_changed(line, ranges, radius=8):
    return any((item["start"] - radius) <= line <= (item["end"] + radius) for item in ranges)


def strip_java_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//.*", "", text)
    return text


def parser():
    arg_parser = argparse.ArgumentParser()
    arg_parser.add_argument("--repo", default=".", help="Repository root to review")
    arg_parser.add_argument("--base", default=None, help="Optional base ref for git diff")
    return arg_parser
