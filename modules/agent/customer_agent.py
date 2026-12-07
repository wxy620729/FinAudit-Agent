from modules.customer.tools import RuleAuditTool
from modules.agent.evidence import build_evidence_from_rule_tool
from modules.agent.report import build_customer_report


class CustomerAuditAgent:
    """
    客户信息审核 Agent v1

    当前 Agent 具备：
    1. 任务规划；
    2. Tool 调用；
    3. Evidence 统一；
    4. 风险决策；
    5. 结构化报告生成。

    当前仅注册 RuleAuditTool。
    后续版本计划增加：
    - LLM Semantic Audit Tool
    - Enterprise Query Tool
    - Address Verification Tool
    - Occupation Standardization Tool
    """

    def __init__(self):
        self.rule_tool = RuleAuditTool()

    def plan(self, customer: dict) -> list[dict]:
        """
        v1 为固定规划。
        后续接入 LLM 后可升级为动态任务规划。
        """
        return [
            {
                "step": 1,
                "task": "customer_rule_audit",
                "reason": "先执行低成本、高确定性的规则审核",
            }
        ]

    def run(self, customer: dict) -> dict:
        plan = self.plan(customer)

        tool_trace = []
        all_evidence = []

        # Step 1: 调用规则审核工具
        rule_result = self.rule_tool.run(customer)

        tool_trace.append({
            "step": 1,
            "tool_name": rule_result.get("tool_name"),
            "status": rule_result.get("status"),
            "reason": plan[0]["reason"],
            "risk_count": rule_result.get("result", {}).get("risk_count", 0),
        })

        all_evidence.extend(
            build_evidence_from_rule_tool(rule_result)
        )

        report = build_customer_report(
            customer=customer,
            evidence=all_evidence,
            tool_trace=tool_trace,
        )

        return {
            "agent_name": "CustomerAuditAgent",
            "agent_version": "v1",
            "plan": plan,
            "report": report,
        }
