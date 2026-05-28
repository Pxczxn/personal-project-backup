#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Validate ai-project-breakdown module-document outputs.

Usage:
  python validate_docs.py DOC_DIR PROJECT_NAME [--partial]

Expected output:
  {PROJECT_NAME}-需求分析.md
  {PROJECT_NAME}-需求拆解.md
  {PROJECT_NAME}-模块拆解总览.md
  modules/{优先级}-M{两位序号}-{模块名}.md

The p0/p1/p2 prefix is a module priority prefix, not a priority-total document.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


MODULE_DOC_RE = re.compile(r"^[Pp][0-2]-M\d+-.+\.md$", re.IGNORECASE)
# 匹配 doc/ 根目录下的 p0-xxx.md / p1-xxx.md（不含 M 序号），如 P0-核心闭环.md
ROOT_PRIORITY_TOTAL_RE = re.compile(r"^[Pp][0-2]-(?!M\d+-).+\.md$", re.IGNORECASE)
# 匹配 doc/ 根目录下的 p0-Mxx.md，这些应该放在 doc/modules/ 下
ROOT_MODULE_RE = re.compile(r"^[Pp][0-2]-M\d+-.+\.md$", re.IGNORECASE)

OLD_ROOT_SUFFIXES = (
    "-需求详细拆解.md",
    "-AI任务卡.md",
    "-辅助分析.md",
    "-项目拆解总目录.md",
)

ANALYSIS_TERMS = [
    "项目目标",
    "当前范围",
    "业务",
    "角色",
    "权限",
    "核心对象",
    "状态",
    "覆盖扫描",
    "风险",
    "待确认",
]

BREAKDOWN_TERMS = [
    "功能清单",
    "用户故事",
    "流程",
    "异常",
    "业务规则",
    "优先级",
    "模块",
    "Backlog",
    "待确认",
]

OVERVIEW_TERMS = [
    "模块拆解",
    "模块清单",
    "优先级",
    "承接",
    "职责",
    "边界",
    "依赖",
    "文档路径",
    "生成状态",
    "并行",
    "追溯",
    "自检",
]

MODULE_TERMS = [
    "模块边界",
    "上游依据",
    "功能拆解",
    "流程",
    "异常",
    "数据库设计",
    "接口设计",
    "页面设计",
    "权限",
    "任务卡",
    "追溯",
    "验收",
    "待确认",
]

MODULE_STRICT_TERMS = [
    "字段",
    "索引",
    "请求",
    "响应",
    "错误",
    "路由",
    "背景",
    "输入",
    "输出",
    "依赖",
    "限制",
]

FORBIDDEN_IN_OVERVIEW = [
    r"^#{1,6}\s*(?:\d+[.、]\s*)?数据库设计\b",
    r"^#{1,6}\s*(?:\d+[.、]\s*)?接口设计\b",
    r"^#{1,6}\s*(?:\d+[.、]\s*)?页面设计\b",
    r"^#{1,6}\s*(?:\d+[.、]\s*)?AI\s*任务卡\b",
    r"Before starting development, inspect the current project root",
]

FORBIDDEN_EMPTY_MARKERS = ["待补充", "TODO", "稍后生成", "略", "N/A"]
TRACE_EMPTY_MARKERS = {"", "-", "/", "无", "暂无", "N/A", "n/a", "NA", "待补充", "TODO"}
MOJIBAKE_MARKERS = ["锟", "�", "閿", "缁", "瀵", "妯", "鎺", "鐢", "寰"]

MD_REF_RE = re.compile(
    r"(?P<path>(?:modules[/\\])?p[0-2]-M\d+-[^`\]\s|()<>]+\.md)", re.IGNORECASE
)
UPSTREAM_ID_RE = re.compile(r"\b(?:R|F|UC|BR)-\d{2,4}\b", re.IGNORECASE)


def add_issue(issues: list[str], path: Path | str, message: str) -> None:
    issues.append(f"{path}: {message}")


def read_utf8(path: Path, issues: list[str]) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        add_issue(issues, path, f"file is not valid UTF-8: {exc}")
        return ""


def check_mojibake(issues: list[str], path: Path, text: str) -> None:
    count = sum(text.count(marker) for marker in MOJIBAKE_MARKERS)
    if count >= 12:
        add_issue(
            issues, path, "text looks mojibake/corrupted; save as UTF-8 Chinese text"
        )


def check_required_terms(
    issues: list[str], path: Path, text: str, terms: list[str]
) -> None:
    for term in terms:
        if term not in text:
            add_issue(issues, path, f"missing required term/section: {term}")


def split_table_row(row: str) -> list[str]:
    # Markdown 表格行解析：去掉首尾 |，按 | 拆分单元格
    # 注意空单元格（||）会保留为空字符串
    row = row.strip()
    if not row.startswith("|"):
        return []
    if row.endswith("|"):
        row = row[:-1]
    if row.startswith("|"):
        row = row[1:]
    return [cell.strip() for cell in row.split("|")]


def split_table_row_preserve(row: str) -> list[str]:
    row = row.rstrip("\n")
    if not row.strip().startswith("|"):
        return []
    if row.endswith("|"):
        row = row[:-1]
    if row.startswith("|"):
        row = row[1:]
    return [cell.strip() for cell in row.split("|")]


def is_separator_row(row: str) -> bool:
    # Markdown 表格分隔行如 |---|---|，不参与数据解析
    cells = split_table_row(row)
    return bool(cells) and all(
        re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells
    )


def table_rows(text: str) -> list[tuple[int, list[str]]]:
    rows: list[tuple[int, list[str]]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        if not line.strip().startswith("|") or is_separator_row(line):
            continue
        cells = split_table_row(line)
        if cells:
            rows.append((line_no, cells))
    return rows


def is_empty_cell(cell: str) -> bool:
    normalized = cell.strip()
    return normalized in TRACE_EMPTY_MARKERS


def header_has(cells: list[str], required: str) -> bool:
    normalized_required = required.replace(" ", "")
    return any(normalized_required in cell.replace(" ", "") for cell in cells)


def extract_module_refs(text: str) -> set[str]:
    # 从模块总览文档中提取所有引用的模块文档文件名
    # 匹配 doc/modules/P0-M01-xxx.md 形式，去重返回
    refs: set[str] = set()
    for match in MD_REF_RE.finditer(text):
        raw = match.group("path").replace("\\", "/")
        refs.add(Path(raw).name)
    return refs


def extract_upstream_ids(text: str) -> set[str]:
    return {match.group(0).upper() for match in UPSTREAM_ID_RE.finditer(text)}


def resolve_doc(doc_dir: Path, project: str, suffix: str, issues: list[str]) -> Path:
    expected = doc_dir / f"{project}-{suffix}.md"
    if expected.exists():
        return expected

    candidates = sorted(doc_dir.glob(f"*-{suffix}.md"))
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        add_issue(
            issues,
            doc_dir,
            f"multiple *-{suffix}.md files found; pass exact project name or keep one: "
            + ", ".join(path.name for path in candidates),
        )
    return expected


def check_old_root_docs(issues: list[str], doc_dir: Path) -> None:
    # 禁止规则 1-3：检查 doc/ 根目录下是否有旧结构文档、优先级总文档、模块文件放错位置
    old_docs = [
        path.name
        for path in sorted(doc_dir.glob("*.md"))
        if path.name.endswith(OLD_ROOT_SUFFIXES)
    ]
    if old_docs:
        add_issue(
            issues,
            doc_dir,
            "old workflow root docs detected; use 需求分析/需求拆解/模块拆解总览 plus doc/modules instead: "
            + ", ".join(old_docs),
        )

    legacy_overviews = [path.name for path in sorted(doc_dir.glob("*-模块拆分总览.md"))]
    if legacy_overviews:
        add_issue(
            issues,
            doc_dir,
            "legacy overview name detected; use {项目名称}-模块拆解总览.md instead: "
            + ", ".join(legacy_overviews),
        )

    priority_totals = [
        path.name
        for path in sorted(doc_dir.glob("p[0-2]-*.md"))
        if ROOT_PRIORITY_TOTAL_RE.match(path.name)
    ]
    if priority_totals:
        add_issue(
            issues,
            doc_dir,
            "priority-total docs detected; p0/p1/p2 must be module-file prefixes under doc/modules, not root documents: "
            + ", ".join(priority_totals),
        )

    root_modules = [
        path.name
        for path in sorted(doc_dir.glob("p[0-2]-M*.md"))
        if ROOT_MODULE_RE.match(path.name)
    ]
    if root_modules:
        add_issue(
            issues,
            doc_dir,
            "module docs must be under doc/modules, not doc root: "
            + ", ".join(root_modules),
        )


def check_forbidden_patterns(
    issues: list[str], path: Path, text: str, patterns: list[str]
) -> None:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.MULTILINE | re.IGNORECASE)
        if match:
            line_no = text[: match.start()].count("\n") + 1
            add_issue(
                issues,
                path,
                f"document boundary leak at line {line_no}: {match.group(0)}",
            )


def check_no_fake_done(issues: list[str], path: Path, text: str) -> None:
    # 防"假完成"：自检标记通过，但文档里还有待补充/TODO 等占位符
    # 搜自检段落附近 1200 字符内是否有"完成/通过"关键字
    if any(marker in text for marker in FORBIDDEN_EMPTY_MARKERS):
        if re.search(r"自检[\s\S]{0,1200}(完成|通过|已完成)", text):
            add_issue(
                issues,
                path,
                "self-check says complete but document still contains TODO/待补充/略 style placeholders",
            )


def check_analysis_doc(issues: list[str], path: Path, partial: bool) -> None:
    if not path.exists():
        add_issue(issues, path, "missing requirement analysis document")
        return
    text = read_utf8(path, issues)
    if not text:
        return
    check_mojibake(issues, path, text)
    check_required_terms(issues, path, text, ANALYSIS_TERMS)
    check_no_fake_done(issues, path, text)
    if not partial:
        for marker in ("[来源]", "[推断]", "[建议]", "[待确认]"):
            if marker not in text:
                add_issue(issues, path, f"missing source marker usage: {marker}")


def check_breakdown_doc(issues: list[str], path: Path, partial: bool) -> set[str]:
    if not path.exists():
        add_issue(issues, path, "missing requirement breakdown document")
        return set()
    text = read_utf8(path, issues)
    if not text:
        return set()
    check_mojibake(issues, path, text)
    check_required_terms(issues, path, text, BREAKDOWN_TERMS)
    check_no_fake_done(issues, path, text)
    ids = extract_upstream_ids(text)
    if not ids:
        add_issue(
            issues,
            path,
            "missing stable upstream requirement/function IDs like R-001/F-001/UC-001/BR-001",
        )
    return ids


def extract_module_assigned_ids(text: str) -> dict[str, set[str]]:
    assigned: dict[str, set[str]] = {}
    for _line_no, cells in table_rows(text):
        joined = " ".join(cells)
        module_match = re.search(r"\bM\d+\b", joined, flags=re.IGNORECASE)
        if not module_match:
            continue
        ids = extract_upstream_ids(joined)
        if ids:
            assigned.setdefault(module_match.group(0).upper(), set()).update(ids)
    return assigned


def module_id_from_filename(path: Path) -> str | None:
    match = re.search(r"\bM\d+\b", path.stem, flags=re.IGNORECASE)
    return match.group(0).upper() if match else None


def check_overview_doc(
    issues: list[str],
    path: Path,
    module_docs: list[Path],
    partial: bool,
    upstream_ids: set[str],
) -> tuple[set[str], set[str], dict[str, set[str]]]:
    if not path.exists():
        add_issue(issues, path, "missing module overview document")
        return set(), set(), {}

    text = read_utf8(path, issues)
    if not text:
        return set(), set(), {}

    check_mojibake(issues, path, text)
    check_required_terms(issues, path, text, OVERVIEW_TERMS)
    check_forbidden_patterns(issues, path, text, FORBIDDEN_IN_OVERVIEW)
    check_no_fake_done(issues, path, text)

    refs = extract_module_refs(text)
    overview_ids = extract_upstream_ids(text)
    module_assigned_ids = extract_module_assigned_ids(text)
    actual_names = {module.name for module in module_docs}

    if not overview_ids:
        add_issue(
            issues,
            path,
            "module overview must reference upstream IDs from the requirement breakdown",
        )
    elif upstream_ids:
        unknown = sorted(overview_ids - upstream_ids)
        if unknown:
            add_issue(
                issues,
                path,
                "module overview references IDs not found in requirement breakdown: "
                + ", ".join(unknown),
            )

    if not refs:
        add_issue(
            issues,
            path,
            "module overview must reference module docs like modules/{优先级}-M{两位序号}-{模块名}.md",
        )

    for name in sorted(refs):
        if name not in actual_names:
            if partial:
                continue
            add_issue(
                issues,
                path,
                f"module overview references missing module document: {name}",
            )

    for name in sorted(actual_names - refs):
        add_issue(
            issues,
            path,
            f"module document exists but is not referenced by overview: {name}",
        )

    rows = table_rows(text)
    if rows:
        header = rows[0][1]
        required_headers = [
            "模块",
            "优先级",
            "承接",
            "职责",
            "边界",
            "依赖",
            "文档",
            "状态",
        ]
        for required in required_headers:
            if not header_has(header, required):
                add_issue(issues, path, f"module table missing column: {required}")

    if not any(name.lower().startswith("p0-") for name in refs | actual_names):
        add_issue(
            issues,
            path,
            "missing P0 module document; P0 minimum viable loop cannot be empty",
        )

    return refs, overview_ids, module_assigned_ids


def check_trace_tables(issues: list[str], path: Path, text: str) -> None:
    # 追溯矩阵要求每行每个单元格都必须有值，禁止空单元格或占位符
    # 通过表头判断哪些表格是追溯矩阵（表头含"功能/流程/数据/接口/页面/任务/验收"关键词）
    if "追溯" not in text:
        add_issue(issues, path, "missing traceability section")
        return

    current_header: list[str] | None = None
    current_header_is_trace = False
    for line_no, line in enumerate(text.splitlines(), start=1):
        if not line.strip().startswith("|"):
            current_header = None
            current_header_is_trace = False
            continue
        if is_separator_row(line):
            continue

        cells = split_table_row_preserve(line)
        if not cells:
            continue

        # 遇到新表：检查表头是否包含追溯矩阵关键词
        if current_header is None:
            current_header = cells
            joined_header = "".join(cells)
            current_header_is_trace = any(
                key in joined_header
                for key in ("功能", "流程", "数据", "接口", "页面", "任务", "验收")
            )
            continue

        # 追溯矩阵的数据行不允许任何单元格为空
        if current_header_is_trace:
            for index, cell in enumerate(cells):
                if is_empty_cell(cell):
                    column = (
                        current_header[index]
                        if index < len(current_header)
                        else f"col{index + 1}"
                    )
                    add_issue(
                        issues,
                        path,
                        f"traceability or design table empty cell near line {line_no}, column '{column}'",
                    )


def check_task_cards(issues: list[str], path: Path, text: str) -> None:
    if "任务卡" not in text:
        add_issue(issues, path, "missing AI task cards")
        return
    for term in ("背景", "输入", "任务", "输出", "依赖", "限制", "验收"):
        if term not in text:
            add_issue(issues, path, f"task cards missing required field: {term}")

    if "Before starting development, inspect the current project root" not in text:
        add_issue(
            issues,
            path,
            "code-development task cards must include the project-root rule",
        )

    if re.search(r"完成整个(系统|项目|大模块)", text):
        add_issue(
            issues,
            path,
            "task card is too large; split it into executable smaller tasks",
        )


def check_module_doc(
    issues: list[str],
    path: Path,
    partial: bool,
    allowed_upstream_ids: set[str],
    assigned_upstream_ids: set[str] | None = None,
) -> None:
    if not MODULE_DOC_RE.match(path.name):
        add_issue(
            issues,
            path,
            "module filename must match {优先级}-M{两位序号}-{模块名}.md (优先级建议大写 P0/P1/P2)",
        )

    text = read_utf8(path, issues)
    if not text:
        return

    check_mojibake(issues, path, text)
    check_required_terms(issues, path, text, MODULE_TERMS)
    module_ids = extract_upstream_ids(text)
    if not module_ids:
        add_issue(
            issues,
            path,
            "module doc must reference upstream IDs from requirement breakdown/module overview",
        )
    elif allowed_upstream_ids:
        unknown = sorted(module_ids - allowed_upstream_ids)
        if unknown:
            add_issue(
                issues,
                path,
                "module doc references IDs not found upstream: " + ", ".join(unknown),
            )
    if assigned_upstream_ids:
        missing = sorted(assigned_upstream_ids - module_ids)
        if missing:
            add_issue(
                issues,
                path,
                "module doc does not reference IDs assigned to this module in overview: "
                + ", ".join(missing),
            )
    if not partial:
        check_required_terms(issues, path, text, MODULE_STRICT_TERMS)
        check_trace_tables(issues, path, text)
        check_task_cards(issues, path, text)
    check_no_fake_done(issues, path, text)


def validate(doc_dir: Path, project: str, partial: bool = False) -> list[str]:
    issues: list[str] = []

    if not doc_dir.exists():
        add_issue(issues, doc_dir, "document directory does not exist")
        return issues

    check_old_root_docs(issues, doc_dir)

    analysis_path = resolve_doc(doc_dir, project, "需求分析", issues)
    breakdown_path = resolve_doc(doc_dir, project, "需求拆解", issues)
    overview_path = resolve_doc(doc_dir, project, "模块拆解总览", issues)

    modules_dir = doc_dir / "modules"
    if not modules_dir.exists():
        add_issue(
            issues, modules_dir, "missing modules directory; expected doc/modules"
        )
        module_docs: list[Path] = []
    else:
        module_docs = sorted(
            path for path in modules_dir.glob("*.md") if path.is_file()
        )
        invalid = [
            path.name for path in module_docs if not MODULE_DOC_RE.match(path.name)
        ]
        if invalid:
            add_issue(
                issues,
                modules_dir,
                "invalid module document filenames: " + ", ".join(invalid),
            )

    check_analysis_doc(issues, analysis_path, partial)
    breakdown_ids = check_breakdown_doc(issues, breakdown_path, partial)
    overview_refs, overview_ids, module_assigned_ids = check_overview_doc(
        issues, overview_path, module_docs, partial, breakdown_ids
    )
    allowed_upstream_ids = breakdown_ids | overview_ids

    if not module_docs:
        if not partial:
            add_issue(
                issues,
                modules_dir,
                "no module documents found; each module must have its own md file",
            )
    else:
        for module_doc in module_docs:
            module_id = module_id_from_filename(module_doc)
            assigned = module_assigned_ids.get(module_id, set()) if module_id else set()
            check_module_doc(
                issues, module_doc, partial, allowed_upstream_ids, assigned
            )

    if partial and overview_refs and not module_docs:
        # Partial mode may be used after overview creation, but the next step must generate modules.
        pass

    return issues


def print_fix_suggestions(issues: list[str]) -> None:
    """Print actionable fix suggestions based on common error patterns."""
    print("\n" + "=" * 80)
    print("FIX SUGGESTIONS")
    print("=" * 80 + "\n")

    has_priority_total = any(
        "priority-total docs detected" in issue for issue in issues
    )
    has_root_module = any(
        "module docs must be under doc/modules" in issue for issue in issues
    )
    has_old_docs = any("old workflow root docs detected" in issue for issue in issues)
    has_missing_ids = any(
        "missing stable upstream" in issue
        or "missing required term" in issue
        and "ID" in issue
        for issue in issues
    )
    has_trace_empty = any(
        "traceability" in issue and "empty cell" in issue for issue in issues
    )
    has_missing_module_ref = any(
        "not referenced by overview" in issue for issue in issues
    )
    has_task_too_large = any("task card is too large" in issue for issue in issues)
    has_boundary_leak = any("document boundary leak" in issue for issue in issues)

    if has_priority_total:
        print("❌ 检测到优先级总文档（如 P0-核心闭环.md）")
        print("   修复：删除这些文件，改为在 doc/modules/ 下创建独立模块文档")
        print("   正确示例：doc/modules/P0-M01-用户权限.md")
        print()

    if has_root_module:
        print("❌ 模块文档放在了 doc/ 根目录")
        print("   修复：将所有 P0-M*.md、P1-M*.md、P2-M*.md 移动到 doc/modules/")
        print()

    if has_old_docs:
        print("❌ 检测到旧版文档结构")
        print("   修复：删除或归档旧文档，使用新的三文档+模块结构")
        print(
            "   必须文档：{项目名}-需求分析.md、{项目名}-需求拆解.md、{项目名}-模块拆解总览.md"
        )
        print()

    if has_missing_ids:
        print("❌ 缺少稳定的需求/功能 ID")
        print("   修复：在需求拆解文档中定义 R-001、F-001、UC-001、BR-001 等 ID")
        print("   然后在模块总览和模块文档中引用这些 ID")
        print()

    if has_trace_empty:
        print("❌ 追溯矩阵有空单元格")
        print(
            "   修复：填充所有追溯矩阵单元格，确保每个功能都有对应的流程、数据表、接口、页面、任务、验收"
        )
        print("   禁止使用：-、/、无、暂无、N/A、待补充、TODO")
        print()

    if has_missing_module_ref:
        print("❌ 模块文档存在但未在总览中引用")
        print("   修复：在模块拆解总览的模块清单表中添加该模块的记录")
        print()

    if has_task_too_large:
        print("❌ 任务卡粒度过大")
        print("   修复：将大任务拆分成小任务，每个任务应该：")
        print("   - 代码行数：50-300 行")
        print("   - 文件数量：1-3 个")
        print("   - 完成时间：AI 10-30 分钟")
        print()

    if has_boundary_leak:
        print("❌ 文档职责混乱（需求分析/拆解/总览包含了数据库/接口/页面设计）")
        print("   修复：将数据库设计、接口设计、页面设计、任务卡移到对应的模块文档中")
        print("   需求分析/拆解/总览只做需求理解和模块划分")
        print()

    print("详细规则请查看 SKILL.md 和 universal-prompt.md")
    print("=" * 80 + "\n")


def print_progress(doc_dir: Path, project: str) -> None:
    """显示文档生成进度"""
    print("\n" + "=" * 80)
    print("📊 文档生成进度")
    print("=" * 80 + "\n")

    core_docs = {
        "需求分析": f"{project}-需求分析.md",
        "需求拆解": f"{project}-需求拆解.md",
        "模块总览": f"{project}-模块拆解总览.md",
    }

    print("核心文档:")
    for name, filename in core_docs.items():
        exists = (doc_dir / filename).exists()
        status = "✅" if exists else "❌"
        print(f"  {status} {name}: {filename}")

    modules_dir = doc_dir / "modules"
    if modules_dir.exists():
        module_docs = list(modules_dir.glob("*.md"))
        p0_count = len([d for d in module_docs if d.name.upper().startswith("P0-")])
        p1_count = len([d for d in module_docs if d.name.upper().startswith("P1-")])
        p2_count = len([d for d in module_docs if d.name.upper().startswith("P2-")])

        print(f"\n模块文档: {len(module_docs)} 个")
        print(f"  - P0 模块: {p0_count} 个 {'✅' if p0_count > 0 else '❌ (至少需要 1 个)'}")
        print(f"  - P1 模块: {p1_count} 个")
        print(f"  - P2 模块: {p2_count} 个")

        if module_docs:
            print(f"\n模块列表:")
            for doc in sorted(module_docs):
                print(f"  - {doc.name}")
    else:
        print(f"\n❌ 模块目录不存在: {modules_dir}")

    print("\n" + "=" * 80 + "\n")


def main() -> int:
    if len(sys.argv) not in {3, 4}:
        print(
            "Usage: python validate_docs.py DOC_DIR PROJECT_NAME [--partial]",
            file=sys.stderr,
        )
        return 2

    doc_dir = Path(sys.argv[1])
    project = sys.argv[2]
    partial = len(sys.argv) == 4 and sys.argv[3] == "--partial"
    if len(sys.argv) == 4 and not partial:
        print(
            "Usage: python validate_docs.py DOC_DIR PROJECT_NAME [--partial]",
            file=sys.stderr,
        )
        return 2

    print_progress(doc_dir, project)

    issues = validate(doc_dir, project, partial=partial)
    if issues:
        print("FAILED")
        print("\n".join(issues))
        print_fix_suggestions(issues)
        return 1

    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
