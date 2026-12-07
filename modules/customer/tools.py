from modules.customer.rules import audit_customer_info


class RuleAuditTool:
    """
    客户信息规则审核工具。

    Agent 不直接依赖 rules.py 的内部实现，而是通过 Tool 统一调用。
    后续可继续加入 LLMAuditTool、EnterpriseQueryTool、AddressQueryTool 等。
    """

    name = "customer_rule_audit"
    description = "审核客户职业、工作单位、联系地址中的确定性及规则型风险"

    def run(self, customer: dict) -> dict:
        occupation = customer.get("occupation", "")
        company = customer.get("company", "")
        address = customer.get("address", "")

        result = audit_customer_info(
            occupation=occupation,
            company=company,
            address=address,
        )

        return {
            "tool_name": self.name,
            "tool_description": self.description,
            "status": "success",
            "input": {
                "occupation": occupation,
                "company": company,
                "address": address,
            },
            "result": result,
        }
