SEMANTIC_RISK_TYPES = {
    "occupation_nonstandard",
    "company_nonstandard",
    "company_name_suspicious",
    "occupation_company_conflict",
}

DETERMINISTIC_RISK_TYPES = {
    "address_empty",
    "address_incomplete",
    "address_missing_district",
    "address_missing_detail",
    "address_missing_number",
    "address_hierarchy_error",
    "nonstandard_place_name",
}


def route_after_rule_audit(customer: dict, evidence: list[dict]) -> dict:
    """
    根据规则审核结果决定下一步。

    v2 暂不真正调用 LLM，而是完成动态路由：
    - finalize_rule_result
    - semantic_review_required
    - enterprise_verification_required
    """

    if not evidence:
        return {
            "route": "finalize_rule_result",
            "reason": "规则审核未发现明显异常，当前版本直接进入低风险结论",
            "next_tools": [],
        }

    evidence_types = {
        item.get("evidence_type")
        for item in evidence
    }

    confidences = [
        float(item.get("confidence", 0.0) or 0.0)
        for item in evidence
    ]

    has_semantic = bool(
        evidence_types & SEMANTIC_RISK_TYPES
    )

    has_company_issue = bool(
        evidence_types
        & {
            "company_nonstandard",
            "company_name_suspicious",
            "occupation_company_conflict",
        }
    )

    has_low_confidence = any(
        c < 0.85
        for c in confidences
    )

    # 单位或跨字段语义问题：未来应优先查企业事实，再做语义判断
    if has_company_issue:
        return {
            "route": "enterprise_verification_required",
            "reason": "发现单位名称或职业—单位关系问题，需要进一步核验企业正式名称、行业或经营范围",
            "next_tools": [
                "enterprise_query",
                "llm_semantic_audit",
            ],
        }

    # 职业语义/低置信度问题：需要 LLM 二次审核
    if has_semantic or has_low_confidence:
        return {
            "route": "semantic_review_required",
            "reason": "存在语义型或低置信度风险，规则不足以直接给出最终结论",
            "next_tools": [
                "llm_semantic_audit",
            ],
        }

    # 高确定性地址等规则问题
    return {
        "route": "finalize_rule_result",
        "reason": "当前风险主要属于高确定性的规则型问题，可直接形成结构化审核结论",
        "next_tools": [],
    }
