"""Document Generator - 结构化文档生成"""

from __future__ import annotations
from datetime import datetime
from enum import Enum


class ExportFormat(str, Enum):
    """导出格式枚举"""
    MARKDOWN = "markdown"
    CURSOR_SPEC = "cursor_spec"
    GITHUB_ISSUE = "github_issue"
    JSON = "json"


def _render_decision_section(
    dim_name: str,
    trigger_condition: str = "",
    decision_category: str = "approval",
    confidence_threshold: float = 0.8,
    fallback_action: str = "",
    stakeholders: list[str] | None = None,
    dependency_graph: dict | None = None,
) -> list[str]:
    """渲染单个决策的详细信息（含依赖图和触发条件）。"""
    lines: list[str] = []
    lines.append(f"#### 决策配置")
    lines.append(f"- **决策类别**：{decision_category}")
    if trigger_condition:
        lines.append(f"- **触发条件**：{trigger_condition}")
    else:
        lines.append(f"- **触发条件**：（待定义）")
    lines.append(f"- **置信度阈值**：{confidence_threshold}")
    if fallback_action:
        lines.append(f"- **降级处理**：{fallback_action}")
    if stakeholders:
        lines.append(f"- **相关方**：{'、'.join(stakeholders)}")

    if dependency_graph and isinstance(dependency_graph, dict):
        lines.append(f"- **依赖图 (depends_on)**：")
        if dependency_graph:
            for dep_id, status in dependency_graph.items():
                lines.append(f"  - `{dep_id}` → 需满足状态: `{status}`")
        else:
            lines.append(f"  （无前置依赖）")

    lines.append("")
    return lines


def _render_decision_dependency_table(dep_reports: dict | None) -> list[str]:
    """渲染决策依赖关系汇总表。"""
    if not dep_reports:
        return []
    lines: list[str] = []
    lines.append("### 决策依赖关系\n")
    lines.append("| 决策ID | 前置依赖 | 下游依赖 | 存在环 |")
    lines.append("|--------|---------|---------|------|")
    for dec_id, report in dep_reports.items():
        prereqs = "; ".join(
            f"{p['id']}({p['condition']})" if p['condition'] else p['id']
            for p in report.get("prerequisites", [])
        ) or "-"
        deps = "; ".join(
            f"{d['id']}({d['condition']})" if d['condition'] else d['id']
            for d in report.get("dependents", [])
        ) or "-"
        has_cycle = "⚠️ 是" if report.get("has_cycle") else "否"
        lines.append(f"| {dec_id[:8]}… | {prereqs} | {deps} | {has_cycle} |")
    lines.append("")

    cycles_list = []
    for _dec_id, report in dep_reports.items():
        for c in report.get("cycles", []):
            if c not in cycles_list:
                cycles_list.append(c)
    if cycles_list:
        lines.append("**检测到的循环依赖**：")
        for c in cycles_list:
            lines.append(f"- `{c}`")
        lines.append("")

    return lines


def generate_document(
    intent: dict, 
    dimensions: dict, 
    closure: dict, 
    format: ExportFormat = ExportFormat.MARKDOWN
) -> str:
    """从需求数据生成结构化文档，支持多种格式"""
    if format == ExportFormat.CURSOR_SPEC:
        return to_cursor_spec(intent, dimensions, closure)
    elif format == ExportFormat.GITHUB_ISSUE:
        return to_github_issue(intent, dimensions, closure)
    elif format == ExportFormat.JSON:
        return to_json(intent, dimensions, closure)
    else:
        return to_markdown(intent, dimensions, closure)


def to_markdown(intent: dict, dimensions: dict, closure: dict) -> str:
    """生成 Markdown 格式文档"""

    domain_name = intent.get("domain_name", "未命名决策域")
    business_context = intent.get("business_context", "")
    decision_purpose = intent.get("decision_purpose", "")
    key_terms = intent.get("key_terms", [])

    dim_list = dimensions.get("dimensions", [])
    flags = closure.get("flags", [])
    overall_score = closure.get("completeness_score", 0)
    check_time = closure.get("checked_at", datetime.now().isoformat())
    dependency_reports = closure.get("dependency_reports", {})

    lines: list[str] = []

    # 1. 概述
    lines.append(f"# {domain_name} - 需求规格说明\n")
    lines.append("## 1. 概述\n")
    lines.append("### 1.1 业务背景\n")
    lines.append(f"{business_context}\n")
    lines.append("### 1.2 决策目标\n")
    lines.append(f"{decision_purpose}\n")

    if key_terms:
        lines.append("### 1.3 术语定义\n")
        lines.append("| 术语 | 定义 |")
        lines.append("|------|------|")
        for term in key_terms:
            lines.append(f"| {term} | （待补充） |")
        lines.append("")

    # 2. 信息维度
    lines.append("## 2. 信息维度\n")
    for i, dim in enumerate(dim_list, 1):
        dim_name = dim.get("name", f"维度{i}")
        dim_desc = dim.get("description", "")
        source_type = dim.get("source_type", "N/A")
        completeness = dim.get("completeness_score", 0)

        lines.append(f"### 2.{i} {dim_name}\n")
        lines.append(f"- **描述**：{dim_desc}")
        lines.append(f"- **来源类型**：{source_type}")
        lines.append(f"- **完整性评分**：{completeness}\n")

        # 决策配置（含依赖图和触发条件）
        decision_cfg = dim.get("decision_config", {})
        if decision_cfg:
            lines.extend(
                _render_decision_section(
                    dim_name=dim_name,
                    trigger_condition=decision_cfg.get("trigger_condition", ""),
                    decision_category=decision_cfg.get("decision_category", "approval"),
                    confidence_threshold=decision_cfg.get("confidence_threshold", 0.8),
                    fallback_action=decision_cfg.get("fallback_action", ""),
                    stakeholders=decision_cfg.get("stakeholders", []),
                    dependency_graph=decision_cfg.get("dependency_graph", {}),
                )
            )

        fields = dim.get("fields", [])
        if fields:
            lines.append("| 字段 | 类型 | 必填 | 数据来源 |")
            lines.append("|------|------|------|---------|")
            for f in fields:
                required = "是" if f.get("required") else "否"
                lines.append(f"| {f.get('name', '')} | {f.get('data_type', '')} | {required} | {f.get('source', '')} |")
            lines.append("")

        questions = dim.get("questions", [])
        if questions:
            lines.append("**引导问题**：")
            for q in questions:
                lines.append(f"- {q}")
            lines.append("")

    # 3. 采集方案
    lines.append("## 3. 采集方案\n")
    for i, dim in enumerate(dim_list, 1):
        dim_name = dim.get("name", f"维度{i}")
        collection_type = "表单录入"
        if dim.get("source_type") == "ERP":
            collection_type = "ERP 自动采集"
        elif dim.get("source_type") == "EXTERNAL_API":
            collection_type = "API 对接"
        elif dim.get("source_type") == "AI":
            collection_type = "AI 推断"

        lines.append(f"### 3.{i} {dim_name}采集\n")
        lines.append(f"- **采集方式**：{collection_type}")
        lines.append(f"- **关联维度**：{dim_name}")
        lines.append("")

    # 4. 闭环验证
    lines.append("## 4. 闭环验证\n")
    lines.append(f"- **整体评分**：{overall_score}")
    lines.append(f"- **验证时间**：{check_time}")
    passed = overall_score >= 0.85
    lines.append(f"- **验证结果**：{'✅ 通过' if passed else '❌ 未通过（阈值 0.85）'}\n")

    if flags:
        lines.append("### 缺口清单\n")
        lines.append("| 类型 | 目标 | 严重程度 | 建议追问 |")
        lines.append("|------|------|---------|---------|")
        for flag in flags:
            lines.append(
                f"| {flag.get('code', '')} | {flag.get('target_id', '')} | "
                f"{flag.get('severity', '')} | {flag.get('suggested_question', '')} |"
            )
        lines.append("")

    # 5. 决策依赖图
    dep_table = _render_decision_dependency_table(dependency_reports)
    if dep_table:
        lines.append("## 5. 决策依赖关系\n")
        lines.extend(dep_table)

    section_idx = 6 if dep_table else 5

    # 附录
    lines.append(f"## {section_idx}. 附录\n")
    lines.append(f"### {section_idx}.1 数据源汇总\n")
    lines.append("| 数据源 | 类型 | 说明 |")
    lines.append("|--------|------|------|")
    seen_sources: set[str] = set()
    for dim in dim_list:
        for f in dim.get("fields", []):
            src = f.get("source", "")
            if src and src not in seen_sources:
                seen_sources.add(src)
                lines.append(f"| {src} | {dim.get('source_type', '')} | {f.get('name', '')} |")
    lines.append("")

    return "\n".join(lines)


def to_cursor_spec(intent: dict, dimensions: dict, closure: dict) -> str:
    """生成 Cursor IDE 规格文件格式（.cursor/spec.md）"""
    domain_name = intent.get("domain_name", "未命名决策域")
    business_context = intent.get("business_context", "")
    decision_purpose = intent.get("decision_purpose", "")
    key_terms = intent.get("key_terms", [])
    dim_list = dimensions.get("dimensions", [])
    flags = closure.get("flags", [])
    overall_score = closure.get("completeness_score", 0)
    
    lines: list[str] = []
    
    # Frontmatter (YAML)
    lines.append("---")
    lines.append("cursor: spec")
    lines.append(f"title: {domain_name}")
    lines.append(f"created: {datetime.now().strftime('%Y-%m-%d')}")
    lines.append("---")
    lines.append("")
    
    # 1. 需求元数据
    lines.append("# 需求规格\n")
    lines.append("## 元数据\n")
    lines.append(f"- **决策域**: {domain_name}")
    lines.append(f"- **业务背景**: {business_context}")
    lines.append(f"- **决策目标**: {decision_purpose}")
    lines.append(f"- **完整性评分**: {overall_score}")
    if key_terms:
        lines.append(f"- **关键术语**: {', '.join(key_terms)}")
    lines.append("")
    
    # 2. 决策配置
    lines.append("## 决策配置\n")
    for i, dim in enumerate(dim_list, 1):
        dim_name = dim.get("name", f"维度{i}")
        decision_cfg = dim.get("decision_config", {})
        if decision_cfg:
            lines.append(f"### {i}. {dim_name}\n")
            lines.append(f"- **决策类别**: {decision_cfg.get('decision_category', 'approval')}")
            trigger = decision_cfg.get('trigger_condition', '')
            lines.append(f"- **触发条件**: {trigger if trigger else '（待定义）'}")
            lines.append(f"- **置信度阈值**: {decision_cfg.get('confidence_threshold', 0.8)}")
            if decision_cfg.get('stakeholders'):
                lines.append(f"- **相关方**: {', '.join(decision_cfg['stakeholders'])}")
            lines.append("")
    
    # 3. 采集点定义
    lines.append("## 采集点定义\n")
    for i, dim in enumerate(dim_list, 1):
        dim_name = dim.get("name", f"维度{i}")
        fields = dim.get("fields", [])
        if fields:
            lines.append(f"### {i}. {dim_name}\n")
            lines.append("| 字段 | 类型 | 必填 | 来源 |")
            lines.append("|------|------|------|------|")
            for f in fields:
                required = "是" if f.get("required") else "否"
                lines.append(f"| {f.get('name', '')} | {f.get('data_type', '')} | {required} | {f.get('source', '')} |")
            lines.append("")
    
    # 4. 反馈闭环规则
    lines.append("## 反馈闭环规则\n")
    if flags:
        lines.append("### 待处理问题\n")
        for flag in flags:
            lines.append(f"- [ ] {flag.get('suggested_question', '')} (类型: {flag.get('code', '')}, 严重程度: {flag.get('severity', '')})")
        lines.append("")
    else:
        lines.append("✅ 无待处理问题\n")
    
    lines.append("---")
    lines.append("*Generated by InfoLoom*")
    
    return "\n".join(lines)


def to_github_issue(intent: dict, dimensions: dict, closure: dict) -> str:
    """生成 GitHub Issue 格式"""
    domain_name = intent.get("domain_name", "未命名决策域")
    business_context = intent.get("business_context", "")
    decision_purpose = intent.get("decision_purpose", "")
    dim_list = dimensions.get("dimensions", [])
    flags = closure.get("flags", [])
    overall_score = closure.get("completeness_score", 0)
    
    lines: list[str] = []
    
    # 标题
    lines.append(f"## 📋 {domain_name}\n")
    
    # 描述
    lines.append("### 业务背景\n")
    lines.append(f"{business_context}\n")
    
    lines.append("### 决策目标\n")
    lines.append(f"{decision_purpose}\n")
    
    # Checklist: 维度完备性
    lines.append("---\n")
    lines.append("### ✅ 维度完备性检查\n")
    for i, dim in enumerate(dim_list, 1):
        dim_name = dim.get("name", f"维度{i}")
        completeness = dim.get("completeness_score", 0)
        checked = "x" if completeness >= 0.8 else " "
        lines.append(f"- [{checked}] {dim_name} (完整性: {completeness})")
    lines.append("")
    
    # Checklist: 闭环检测
    lines.append("### 🔄 闭环检测\n")
    passed = overall_score >= 0.85
    lines.append(f"- [{'x' if passed else ' '}] 整体完整性评分 ≥ 0.85 ({overall_score})")
    if flags:
        lines.append(f"- [ ] 处理所有缺口 ({len(flags)} 项)")
        for flag in flags:
            lines.append(f"  - [ ] {flag.get('suggested_question', '')}")
    else:
        lines.append("- [x] 无缺口")
    lines.append("")
    
    # 待确认项
    lines.append("### ❓ 待确认项\n")
    pending_questions = []
    for dim in dim_list:
        questions = dim.get("questions", [])
        pending_questions.extend(questions)
    
    if pending_questions:
        for q in pending_questions:
            lines.append(f"- [ ] {q}")
    else:
        lines.append("无待确认项\n")
    
    # Labels 建议
    lines.append("---\n")
    lines.append("### 🏷️ 建议标签\n")
    labels = ["requirement"]
    if overall_score < 0.85:
        labels.append("needs-clarification")
    else:
        labels.append("ready-for-dev")
    lines.append(f"Labels: `{'` `'.join(labels)}`\n")
    
    lines.append("---")
    lines.append("*Generated by InfoLoom*")
    
    return "\n".join(lines)


def to_json(intent: dict, dimensions: dict, closure: dict) -> str:
    """生成 JSON 格式（便于程序化处理）"""
    import json
    
    output = {
        "metadata": {
            "domain_name": intent.get("domain_name", ""),
            "business_context": intent.get("business_context", ""),
            "decision_purpose": intent.get("decision_purpose", ""),
            "key_terms": intent.get("key_terms", []),
            "generated_at": datetime.now().isoformat()
        },
        "dimensions": dimensions.get("dimensions", []),
        "closure": {
            "overall_score": closure.get("completeness_score", 0),
            "passed": closure.get("completeness_score", 0) >= 0.85,
            "flags": closure.get("flags", []),
            "checked_at": closure.get("checked_at", "")
        }
    }
    
    return json.dumps(output, ensure_ascii=False, indent=2)
