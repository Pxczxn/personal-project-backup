import re
import xml.etree.ElementTree as ET
from pathlib import Path

from review_common import (
    is_java_file,
    is_mapper_xml,
    line_in_ranges,
    nearby_changed,
    parser,
    read_json,
    relpath,
    repo_path,
    strip_java_comments,
    write_json,
)


METHOD_RE = re.compile(
    r"^\s*(?:public|protected|private)?\s*(?:static\s+)?(?:final\s+)?(?:[\w<>\[\], ?]+\s+)+(?P<name>\w+)\s*\((?P<params>[^)]*)\)\s*(?:throws\s+[^{]+)?\{?"
)
ANNOTATION_RE = re.compile(r"^\s*@(?P<name>[\w.]+)")
IMPORT_RE = re.compile(r"^\s*import\s+(?P<name>[\w.*]+);")
CALL_RE = re.compile(r"\b(?P<name>\w+)\s*\(")

CONTROLLER_ANNOTATIONS = {
    "RestController",
    "Controller",
    "RequestMapping",
    "GetMapping",
    "PostMapping",
    "PutMapping",
    "DeleteMapping",
    "PatchMapping",
}
MQ_ANNOTATIONS = {"KafkaListener", "RabbitListener", "RocketMQMessageListener", "JmsListener"}
ASYNC_ANNOTATIONS = {"Async"}
TX_ANNOTATIONS = {"Transactional"}

OWNERSHIP_MARKERS = [
    "currentUser",
    "current_user",
    "principal",
    "authentication",
    "SecurityContext",
    "getLoginUser",
    "getCurrentUser",
    "checkOwner",
    "checkPermission",
    "hasPermission",
]
IDEMPOTENCY_MARKERS = ["messageId", "msgId", "dedupe", "idempotent", "processed", "exists", "unique"]
TENANT_QUERY_MARKERS = ["tenant", "user_id", "userId", "owner_id", "ownerId", "account_id", "accountId"]


def ensure_tree_sitter_java_available():
    try:
        import tree_sitter  # noqa: F401
        import tree_sitter_java  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "tree-sitter-java is the selected AST-lite parser. Install dependencies with "
            "`python -m pip install -r requirements.txt` from the code-review-gate skill directory."
        ) from exc


def normalize_annotation(value):
    return value.split(".")[-1]


def changed_ranges_for(diff_context, file_path):
    for item in diff_context.get("changed_files", []):
        if item["file"] == file_path:
            return item.get("hunks", [])
    return []


def method_blocks(lines):
    methods = []
    pending_annotations = []
    current = None
    brace_depth = 0

    for index, line in enumerate(lines, start=1):
        annotation = ANNOTATION_RE.match(line)
        if annotation and current is None:
            pending_annotations.append({"name": normalize_annotation(annotation.group("name")), "line": index})

        stripped = line.strip()
        match = METHOD_RE.match(line)
        if (
            match
            and not stripped.startswith(("if", "for", "while", "switch", "catch", "return"))
            and not stripped.endswith(";")
        ):
            current = {
                "name": match.group("name"),
                "line": index,
                "end_line": index,
                "params": match.group("params"),
                "annotations": pending_annotations,
                "body_lines": [],
            }
            pending_annotations = []
            brace_depth = line.count("{") - line.count("}")
            if brace_depth <= 0 and "{" not in line:
                brace_depth = 1
            continue

        if current is not None:
            current["body_lines"].append({"line": index, "text": line})
            brace_depth += line.count("{") - line.count("}")
            current["end_line"] = index
            if brace_depth <= 0:
                methods.append(current)
                current = None
                brace_depth = 0

    if current is not None:
        methods.append(current)
    return methods


def scan_java(repo, file_path, ranges):
    abs_path = repo / file_path
    text = abs_path.read_text(encoding="utf-8", errors="replace")
    clean_text = strip_java_comments(text)
    lines = clean_text.splitlines()
    imports = []
    annotations = []
    calls = []
    facts = []

    for index, line in enumerate(lines, start=1):
        import_match = IMPORT_RE.match(line)
        if import_match:
            imports.append({"name": import_match.group("name"), "line": index})
        annotation_match = ANNOTATION_RE.match(line)
        if annotation_match:
            annotations.append({"name": normalize_annotation(annotation_match.group("name")), "line": index})
        if nearby_changed(index, ranges):
            for call_match in CALL_RE.finditer(line):
                calls.append({"name": call_match.group("name"), "line": index})

    methods = method_blocks(lines)
    changed_methods = []
    for method in methods:
        if any(method["line"] <= changed <= method["end_line"] for changed_range in ranges for changed in range(changed_range["start"], changed_range["end"] + 1)):
            body_text = "\n".join(item["text"] for item in method["body_lines"])
            annotation_names = {item["name"] for item in method["annotations"]}
            fact_names = set()
            if any(marker in body_text for marker in OWNERSHIP_MARKERS):
                fact_names.add("ownership_check_detected")
            if any(marker in body_text for marker in TENANT_QUERY_MARKERS) or re.search(r"\bselect\w*By(User|Tenant|Owner|Account)", body_text):
                fact_names.add("tenant_resource_query")
            if any(marker in body_text for marker in IDEMPOTENCY_MARKERS):
                fact_names.add("idempotency_marker_detected")
            if "finally" in body_text:
                fact_names.add("finally_detected")
            changed_methods.append(
                {
                    "name": method["name"],
                    "line": method["line"],
                    "end_line": method["end_line"],
                    "params": method["params"],
                    "annotations": list(annotation_names),
                    "facts": sorted(fact_names),
                    "body": body_text,
                }
            )
            for fact in fact_names:
                facts.append({"type": fact, "line": method["line"], "symbol": method["name"]})

    marker_names = {item["name"] for item in annotations}
    marker_imports = {item["name"] for item in imports}
    return {
        "file": file_path,
        "language": "java",
        "parser": "tree-sitter-java-selected; lightweight scanner fallback",
        "imports": imports,
        "annotations": annotations,
        "method_calls": calls,
        "changed_methods": changed_methods,
        "facts": facts,
        "markers": {
            "controller": bool(marker_names & CONTROLLER_ANNOTATIONS) or any("web.bind.annotation" in name for name in marker_imports),
            "transactional": bool(marker_names & TX_ANNOTATIONS),
            "async": bool(marker_names & ASYNC_ANNOTATIONS),
            "mq": bool(marker_names & MQ_ANNOTATIONS),
            "redis": "RedisTemplate" in clean_text or "RedissonClient" in clean_text or "RLock" in clean_text,
        },
    }


def scan_xml(repo, file_path, ranges):
    abs_path = repo / file_path
    text = abs_path.read_text(encoding="utf-8", errors="replace")
    facts = []
    patterns = []
    lines = text.splitlines()
    for index, line in enumerate(lines, start=1):
        if not nearby_changed(index, ranges):
            continue
        lower = line.lower()
        if any(token in lower for token in ["select", "update", "delete", "insert"]):
            patterns.append({"line": index, "text": line.strip()})
        if any(marker.lower() in lower for marker in TENANT_QUERY_MARKERS):
            facts.append({"type": "tenant_resource_query", "line": index, "symbol": "mapper_xml"})
    try:
        ET.fromstring(text)
        xml_valid = True
    except ET.ParseError:
        xml_valid = False
    return {
        "file": file_path,
        "language": "xml",
        "parser": "xml.etree.ElementTree",
        "xml_valid": xml_valid,
        "mapper_patterns": patterns,
        "facts": facts,
    }


def scan(repo):
    ensure_tree_sitter_java_available()
    diff_context = read_json(repo, "diff_context.json")
    files = []
    for item in diff_context.get("changed_files", []):
        file_path = item["file"]
        abs_path = repo / file_path
        if not abs_path.exists():
            continue
        ranges = changed_ranges_for(diff_context, file_path)
        if is_java_file(file_path):
            files.append(scan_java(repo, file_path, ranges))
        elif is_mapper_xml(file_path):
            files.append(scan_xml(repo, file_path, ranges))
    return {"schema_version": 1, "files": files}


def main():
    args = parser().parse_args()
    repo = repo_path(args.repo)
    payload = scan(repo)
    write_json(repo, "code_scan.json", payload)
    print(f"wrote .ai-review/code_scan.json ({len(payload['files'])} files)")


if __name__ == "__main__":
    main()
