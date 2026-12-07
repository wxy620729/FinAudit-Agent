RISK_SCORE = {
    "none": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
}


def decide_overall_risk(evidence: list[dict]) -> str:
    if not evidence:
        return "none"

    max_score = max(
        RISK_SCORE.get(item.get("risk_level", "low"), 1)
        for item in evidence
    )

    for level, score in RISK_SCORE.items():
        if score == max_score:
            return level

    return "low"


def build_customer_report(
    customer: dict,
    evidence: list[dict],
    tool_trace: list[dict],
) -> dict:
    """
    生成客户信息审核结构化报告。
    """
    overall_risk_level = decide_overall_risk(evidence)

    if not evidence:
        audit_result = "pass"
        manual_review = False
        conclusion = "未发现当前规则范围内的明显异常"
    else:
        audit_result = "manual_review"
        manual_review = True
        conclusion = "发现客户信息风险项，建议进一步核验或人工复核"

    return {
        "audit_result": audit_result,
        "overall_risk_level": overall_risk_level,
        "manual_review_required": manual_review,
        "conclusion": conclusion,
        "customer_snapshot": {
            "occupation": customer.get("occupation", ""),
            "company": customer.get("company", ""),
            "address": customer.get("address", ""),
        },
        "risk_count": len(evidence),
        "evidence": evidence,
        "tool_trace": tool_trace,
    }
