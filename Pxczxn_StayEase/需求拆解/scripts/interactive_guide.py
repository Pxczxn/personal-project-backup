#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 项目拆解八步法 - 交互式引导脚本
帮助用户逐步完成项目拆解流程
"""

import os
import sys
import subprocess
from pathlib import Path


def print_header(text):
    """打印标题"""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")


def print_step(step, title):
    """打印步骤"""
    print(f"\n【步骤 {step}】{title}")
    print("-" * 60)


def ask_yes_no(question, default=True):
    """询问是/否问题"""
    hint = "[Y/n]" if default else "[y/N]"
    answer = input(f"{question} {hint}: ").strip().lower()
    if not answer:
        return default
    return answer in ['y', 'yes', '是']


def ask_input(question, default=None):
    """询问输入问题"""
    if default:
        answer = input(f"{question} [默认: {default}]: ").strip()
        return answer if answer else default
    else:
        answer = input(f"{question}: ").strip()
        while not answer:
            print("❌ 此项必填，请重新输入")
            answer = input(f"{question}: ").strip()
        return answer


def check_file_exists(file_path):
    """检查文件是否存在"""
    return Path(file_path).exists()


def run_validation(doc_dir, project_name):
    """运行文档校验"""
    script_path = Path(__file__).parent / "validate_docs.py"
    if not script_path.exists():
        print("❌ 找不到 validate_docs.py 脚本")
        return False
    
    try:
        result = subprocess.run(
            [sys.executable, str(script_path), doc_dir, project_name],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return result.returncode == 0
    except Exception as e:
        print(f"❌ 运行校验脚本失败: {e}")
        return False


def main():
    # 交互式引导：提示用户在各阶段调用 AI 生成对应文档
    # 不直接生成文档，只引导流程和输出命令建议
    print_header("AI 项目拆解八步法 - 交互式引导")
    
    print("欢迎使用 AI 项目拆解八步法！")
    print("本脚本将引导你完成从 PRD 到开发文档的完整拆解流程。")
    print("\n📚 完整流程包括：")
    print("  1. 需求分析")
    print("  2. 需求拆解")
    print("  3. 模块拆解总览")
    print("  4. 模块文档生成（P0 → P1 → P2）")
    print("  5. 文档校验")
    
    # 步骤 1：项目信息
    print_step(1, "项目信息")
    project_name = ask_input("请输入项目名称（英文，如 StayEase）")
    doc_dir = ask_input("请输入文档输出目录", f"doc/{project_name}")
    
    # 创建目录
    doc_path = Path(doc_dir)
    if not doc_path.exists():
        doc_path.mkdir(parents=True, exist_ok=True)
        print(f"✅ 已创建目录: {doc_dir}")
    
    modules_path = doc_path / "modules"
    if not modules_path.exists():
        modules_path.mkdir(parents=True, exist_ok=True)
        print(f"✅ 已创建目录: {doc_dir}/modules")
    
    # 步骤 2：PRD 文件
    print_step(2, "PRD 文件")
    print("请确保你已经准备好 PRD 或需求草稿文件。")
    prd_path = ask_input("请输入 PRD 文件路径（可选，按回车跳过）", "")
    
    if prd_path and check_file_exists(prd_path):
        print(f"✅ 找到 PRD 文件: {prd_path}")
    elif prd_path:
        print(f"⚠️  找不到文件: {prd_path}")
        print("   你可以稍后手动提供 PRD 内容给 AI")
    
    # 步骤 3：需求分析
    print_step(3, "需求分析")
    print("现在开始第一阶段：需求分析")
    print("\n📝 需求分析文档包括：")
    print("  - 项目概述（背景、目标、范围、约束）")
    print("  - 用户与角色")
    print("  - 核心需求清单")
    print("  - 用例场景")
    print("  - 业务规则")
    print("  - 非功能需求")
    
    req_analysis_path = doc_path / f"{project_name}-需求分析.md"
    if check_file_exists(req_analysis_path):
        print(f"✅ 已存在需求分析文档: {req_analysis_path}")
        if not ask_yes_no("是否重新生成？", False):
            print("⏭️  跳过需求分析")
        else:
            print("\n💡 请在 AI 对话中输入：")
            print(f"   根据 PRD 生成需求分析文档，输出到 {req_analysis_path}")
            input("\n按回车继续...")
    else:
        print("\n💡 请在 AI 对话中输入：")
        print(f"   根据 PRD 生成需求分析文档，输出到 {req_analysis_path}")
        input("\n按回车继续...")
    
    # 步骤 4：需求拆解
    print_step(4, "需求拆解")
    print("现在开始第二阶段：需求拆解")
    print("\n📝 需求拆解文档包括：")
    print("  - 功能清单（F-xxx）")
    print("  - 用例拆解（UC-xxx）")
    print("  - 业务规则拆解（BR-xxx）")
    print("  - 优先级建议（P0/P1/P2）")
    print("  - 模块候选映射")
    
    req_breakdown_path = doc_path / f"{project_name}-需求拆解.md"
    if check_file_exists(req_breakdown_path):
        print(f"✅ 已存在需求拆解文档: {req_breakdown_path}")
        if not ask_yes_no("是否重新生成？", False):
            print("⏭️  跳过需求拆解")
        else:
            print("\n💡 请在 AI 对话中输入：")
            print(f"   根据需求分析生成需求拆解文档，输出到 {req_breakdown_path}")
            input("\n按回车继续...")
    else:
        print("\n💡 请在 AI 对话中输入：")
        print(f"   根据需求分析生成需求拆解文档，输出到 {req_breakdown_path}")
        input("\n按回车继续...")
    
    # 步骤 5：模块拆解总览
    print_step(5, "模块拆解总览")
    print("现在开始第三阶段：模块拆解总览")
    print("\n📝 模块拆解总览文档包括：")
    print("  - 模块清单表（M01, M02, ...）")
    print("  - 模块依赖关系")
    print("  - P0 最小可用闭环说明")
    print("  - 全局追溯总表")
    
    module_overview_path = doc_path / f"{project_name}-模块拆解总览.md"
    if check_file_exists(module_overview_path):
        print(f"✅ 已存在模块拆解总览文档: {module_overview_path}")
        if not ask_yes_no("是否重新生成？", False):
            print("⏭️  跳过模块拆解总览")
        else:
            print("\n💡 请在 AI 对话中输入：")
            print(f"   根据需求拆解生成模块拆解总览文档，输出到 {module_overview_path}")
            input("\n按回车继续...")
    else:
        print("\n💡 请在 AI 对话中输入：")
        print(f"   根据需求拆解生成模块拆解总览文档，输出到 {module_overview_path}")
        input("\n按回车继续...")
    
    # 步骤 6：模块文档生成
    print_step(6, "模块文档生成")
    print("现在开始第四阶段：模块文档生成")
    print("\n📝 模块文档包括：")
    print("  - 模块边界")
    print("  - 功能拆解")
    print("  - 流程设计")
    print("  - 数据库设计")
    print("  - 接口设计")
    print("  - 页面设计")
    print("  - AI 任务卡")
    print("  - 验收标准")
    
    print("\n⚠️  建议按优先级顺序生成模块文档：")
    print("  1. 先生成所有 P0 模块")
    print("  2. 再生成所有 P1 模块")
    print("  3. 最后生成所有 P2 模块")
    
    if ask_yes_no("是否开始生成模块文档？"):
        print("\n💡 请在 AI 对话中输入：")
        print(f"   根据模块拆解总览，逐个生成模块文档到 {doc_dir}/modules/")
        print("   例如：生成 P0-M01-用户权限.md")
        input("\n按回车继续...")
    else:
        print("⏭️  跳过模块文档生成")
    
    # 步骤 7：文档校验
    print_step(7, "文档校验")
    print("现在开始第五阶段：文档校验")
    print("\n🔍 校验内容包括：")
    print("  - 文件编码（UTF-8）")
    print("  - 文档结构完整性")
    print("  - ID 格式和唯一性")
    print("  - 上下游追溯关系")
    print("  - 任务卡完整性")
    
    if ask_yes_no("是否运行文档校验？"):
        print("\n🔄 正在运行校验...")
        success = run_validation(doc_dir, project_name)
        if success:
            print("\n✅ 文档校验通过！")
        else:
            print("\n❌ 文档校验失败，请根据错误提示修复后重新校验")
            print(f"\n💡 手动运行校验命令：")
            print(f"   python scripts/validate_docs.py {doc_dir} {project_name}")
    else:
        print("⏭️  跳过文档校验")
        print(f"\n💡 稍后可以手动运行校验：")
        print(f"   python scripts/validate_docs.py {doc_dir} {project_name}")
    
    # 完成
    print_header("完成")
    print("🎉 恭喜！你已经完成了 AI 项目拆解八步法的引导流程。")
    print("\n📂 生成的文档位于：")
    print(f"   {doc_dir}/")
    print("\n📚 下一步：")
    print("  1. 检查生成的文档是否符合预期")
    print("  2. 根据任务卡开始开发")
    print("  3. 定期更新文档（如有需求变更）")
    print("\n💡 提示：")
    print("  - 可以使用 validate_docs.py 随时校验文档")
    print("  - 可以参考 templates/ 目录下的模板文件")
    print("  - 遇到问题可以查看 CHANGELOG.md 和 README.md")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断，退出程序")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n❌ 发生错误: {e}")
        sys.exit(1)
