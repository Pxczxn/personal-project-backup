from review_common import is_java_file, is_mapper_xml, parser, repo_path, run_git, write_json


def parse_num(value, default):
    if not value:
        return default
    return int(value)


def parse_unified_diff(diff_text):
    files = {}
    current = None
    new_line = None

    for raw_line in diff_text.splitlines():
        if raw_line.startswith("diff --git "):
            current = None
            continue
        if raw_line.startswith("+++ b/"):
            current = raw_line[6:]
            files.setdefault(current, {"file": current, "hunks": [], "changed_lines": []})
            continue
        if current and raw_line.startswith("@@"):
            header = raw_line.split("@@")[1].strip()
            new_part = next(part for part in header.split() if part.startswith("+"))
            if "," in new_part:
                start_text, count_text = new_part[1:].split(",", 1)
                start = int(start_text)
                count = int(count_text)
            else:
                start = int(new_part[1:])
                count = 1
            end = start + max(count - 1, 0)
            files[current]["hunks"].append({"start": start, "end": end})
            new_line = start
            continue
        if not current or new_line is None:
            continue
        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            files[current]["changed_lines"].append(new_line)
            new_line += 1
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            continue
        else:
            new_line += 1

    return list(files.values())


def collect(repo, base=None):
    args = ["diff", "--unified=0"]
    if base:
        args.append(base)
    diff_text = run_git(repo, args)
    files = parse_unified_diff(diff_text)
    seen = {item["file"] for item in files}
    for file_path in untracked_review_files(repo):
        if file_path in seen:
            continue
        line_count = len((repo / file_path).read_text(encoding="utf-8", errors="replace").splitlines())
        if line_count == 0:
            continue
        files.append(
            {
                "file": file_path,
                "hunks": [{"start": 1, "end": line_count}],
                "changed_lines": list(range(1, line_count + 1)),
                "untracked": True,
            }
        )
    return {
        "schema_version": 1,
        "base": base,
        "changed_files": files,
        "stats": {
            "file_count": len(files),
            "changed_line_count": sum(len(item["changed_lines"]) for item in files),
        },
    }


def untracked_review_files(repo):
    output = run_git(repo, ["ls-files", "--others", "--exclude-standard"], allow_fail=True)
    files = []
    for raw in output.splitlines():
        path = raw.strip().replace("\\", "/")
        if is_java_file(path) or is_mapper_xml(path):
            files.append(path)
    return files


def main():
    args = parser().parse_args()
    repo = repo_path(args.repo)
    payload = collect(repo, args.base)
    write_json(repo, "diff_context.json", payload)
    print(f"wrote .ai-review/diff_context.json ({payload['stats']['file_count']} files)")


if __name__ == "__main__":
    main()
