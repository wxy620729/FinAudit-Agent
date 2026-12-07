def generate_mock_report(customer_result: dict):
    risks = customer_result.get("risks", [])
    risk_level = "low"
    if any(r.get("level") == "high" for r in risks):
        risk_level = "high"
    elif any(r.get("level") == "medium" for r in risks):
        risk_level = "medium"

    return {
        "audit_conclusion": "建议人工复核" if risks else "审核通过",
        "risk_level": risk_level,
        "risk_count": len(risks),
        "evidence": risks,
        "note": "当前为MVP模拟报告，后续接入视频、ASR、外部工具和LLM Agent。"
    }
