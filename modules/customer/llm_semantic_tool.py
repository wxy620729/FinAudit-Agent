import json
from typing import Any


class LLMSemanticAuditTool:
    """
    客户信息语义审核 Tool v1。

    当前仅完成接口、Prompt、输出 Schema 与未来 Provider 接入点。
    当前不会伪造 LLM 结果。
    """

    name = "llm_semantic_audit"

    def __init__(self, provider=None):
        self.provider = provider

    def build_prompt(
        self,
        customer: dict,
        rule_evidence: list[dict],
        enterprise_evidence: dict | None = None,
    ) -> str:
        payload = {
            "customer": {
                "occupation": customer.get("occupation", ""),
                "company": customer.get("company", ""),
                "address": customer.get("address", ""),
            },
            "rule_evidence": rule_evidence,
            "enterprise_evidence": enterprise_evidence,
        }

        return f"""
你是证券业务办理客户信息审核助手。

任务：
1. 识别职业表达是否口语化或不规范；
2. 给出可能的标准职业候选；
3. 判断职业与工作单位之间是否存在潜在语义冲突；
4. 如企业事实不足，明确要求企业信息核验；
5. 不得把“可能存在冲突”直接表述为“客户一定填写错误”；
6. 必须输出严格 JSON，不要输出 Markdown。

输入数据：
{json.dumps(payload, ensure_ascii=False, indent=2)}

输出 JSON 结构：
{{
  "normalized_occupation": null,
  "occupation_candidates": [],
  "semantic_risks": [
    {{
      "type": "occupation_nonstandard | occupation_company_conflict | other",
      "level": "low | medium | high",
      "message": "",
      "reason": "",
      "confidence": 0.0
    }}
  ],
  "requires_enterprise_verification": false,
  "requires_manual_review": false,
  "overall_confidence": 0.0,
  "summary": ""
}}
""".strip()

    def expected_output_schema(self) -> dict:
        return {
            "normalized_occupation": None,
            "occupation_candidates": [],
            "semantic_risks": [],
            "requires_enterprise_verification": False,
            "requires_manual_review": False,
            "overall_confidence": 0.0,
            "summary": "",
        }

    def validate_output(self, data: dict) -> dict:
        required_keys = {
            "normalized_occupation",
            "occupation_candidates",
            "semantic_risks",
            "requires_enterprise_verification",
            "requires_manual_review",
            "overall_confidence",
            "summary",
        }

        missing = required_keys - set(data.keys())
        if missing:
            raise ValueError(f"LLM 输出缺少字段: {sorted(missing)}")

        if not isinstance(data["occupation_candidates"], list):
            raise ValueError("occupation_candidates 必须为 list")

        if not isinstance(data["semantic_risks"], list):
            raise ValueError("semantic_risks 必须为 list")

        return data

    def _parse_provider_response(self, raw: Any) -> dict:
        if isinstance(raw, dict):
            return self.validate_output(raw)

        if isinstance(raw, str):
            return self.validate_output(json.loads(raw))

        raise ValueError(f"不支持的模型输出类型: {type(raw).__name__}")

    def run(
        self,
        customer: dict,
        rule_evidence: list[dict] | None = None,
        enterprise_evidence: dict | None = None,
    ) -> dict:
        rule_evidence = rule_evidence or []

        prompt = self.build_prompt(
            customer=customer,
            rule_evidence=rule_evidence,
            enterprise_evidence=enterprise_evidence,
        )

        if self.provider is None:
            return {
                "tool_name": self.name,
                "status": "model_not_configured",
                "model_configured": False,
                "message": "LLMSemanticAuditTool 接口已就绪，但当前尚未接入真实本地大模型。",
                "input": {
                    "customer": customer,
                    "rule_evidence": rule_evidence,
                    "enterprise_evidence": enterprise_evidence,
                },
                "prompt_preview": prompt,
                "expected_output_schema": self.expected_output_schema(),
                "result": None,
            }

        raw = self.provider.generate(prompt)
        result = self._parse_provider_response(raw)

        return {
            "tool_name": self.name,
            "status": "success",
            "model_configured": True,
            "input": {
                "customer": customer,
                "rule_evidence": rule_evidence,
                "enterprise_evidence": enterprise_evidence,
            },
            "result": result,
        }
