def build_evidence_from_rule_tool(tool_result: dict) -> list[dict]:
    """
    将 RuleAuditTool 输出统一转换为 Evidence。

    Evidence 是后续所有 Tool 的统一证据格式。
    """
    result = tool_result.get("result", {})
    risks = result.get("risks", [])

    evidence = []

    for index, risk in enumerate(risks, start=1):
        evidence.append({
            "evidence_id": f"rule-{index:03d}",
            "source_tool": tool_result.get("tool_name", "unknown"),
            "evidence_type": risk.get("type", "unknown"),
            "risk_level": risk.get("level", "low"),
            "message": risk.get("message", ""),
            "suggestion": risk.get("suggestion", ""),
            "confidence": risk.get("confidence", 0.0),
            "original_value": risk.get("original_value"),
            "normalized_value": risk.get("normalized_value"),
        })

    return evidence
