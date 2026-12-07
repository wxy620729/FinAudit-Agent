from typing import Any


class EnterpriseQueryTool:
    """
    企业信息核验 Tool v1。

    当前版本仅固定输入、输出、Provider 抽象和异常状态，
    不会伪造任何企业事实。
    """

    name = "enterprise_query"

    def __init__(self, provider=None):
        self.provider = provider

    def expected_output_schema(self) -> dict:
        return {
            "query_name": "",
            "matched": False,
            "official_name": None,
            "organization_type": None,
            "industry": None,
            "business_scope": None,
            "registered_status": None,
            "source": None,
            "source_url": None,
            "confidence": 0.0,
            "notes": "",
        }

    def validate_output(self, data: dict) -> dict:
        required = {
            "query_name",
            "matched",
            "official_name",
            "organization_type",
            "industry",
            "business_scope",
            "registered_status",
            "source",
            "source_url",
            "confidence",
            "notes",
        }

        missing = required - set(data.keys())
        if missing:
            raise ValueError(
                f"企业查询结果缺少字段: {sorted(missing)}"
            )

        if not isinstance(data["matched"], bool):
            raise ValueError("matched 必须为 bool")

        if not isinstance(data["confidence"], (int, float)):
            raise ValueError("confidence 必须为数字")

        if not 0 <= float(data["confidence"]) <= 1:
            raise ValueError("confidence 必须位于 0~1")

        return data

    def run(self, company_name: str) -> dict:
        company_name = (company_name or "").strip()

        if not company_name:
            return {
                "tool_name": self.name,
                "status": "invalid_input",
                "provider_configured": self.provider is not None,
                "message": "工作单位名称为空，无法执行企业信息核验。",
                "result": None,
            }

        if self.provider is None:
            return {
                "tool_name": self.name,
                "status": "provider_not_configured",
                "provider_configured": False,
                "message": (
                    "EnterpriseQueryTool 接口已就绪，"
                    "但当前尚未接入真实企业信息查询服务。"
                ),
                "query": {
                    "company_name": company_name
                },
                "expected_output_schema": self.expected_output_schema(),
                "result": None,
            }

        raw: Any = self.provider.query(company_name)

        if not isinstance(raw, dict):
            raise ValueError(
                f"Enterprise Provider 返回类型错误: {type(raw).__name__}"
            )

        result = self.validate_output(raw)

        return {
            "tool_name": self.name,
            "status": "success",
            "provider_configured": True,
            "query": {
                "company_name": company_name
            },
            "result": result,
        }
