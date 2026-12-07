from modules.customer.tools import RuleAuditTool
from modules.agent.evidence import build_evidence_from_rule_tool
from modules.agent.report import build_customer_report
from modules.agent.router import route_after_rule_audit


class CustomerAuditAgentV2:
    """
    客户信息审核 Agent v2

    与 v1 的区别：
    v1：固定调用 RuleAuditTool 后直接结束。
    v2：规则审核后，根据 Evidence 自动路由下一阶段。

    当前尚未接入真实 LLM / 企业查询服务，因此：
    - 高确定性规则问题：可直接形成结论；
    - 语义型问题：返回 pending_semantic_review；
    - 企业事实核验问题：返回 pending_enterprise_verification。

    后续 GPU / 本地模型接入后，再实现真实 Tool。
    """

    def __init__(self):
        self.rule_tool = RuleAuditTool()

    def run(self, customer: dict) -> dict:
        plan = []
        tool_trace = []
        all_evidence = []

        # Step 1: 规则审核
        plan.append({
            "step": 1,
            "task": "customer_rule_audit",
            "reason": "优先执行低成本、高确定性的规则审核",
        })

        rule_result = self.rule_tool.run(customer)

        tool_trace.append({
            "step": 1,
            "tool_name": rule_result.get("tool_name"),
            "status": rule_result.get("status"),
            "risk_count": rule_result.get("result", {}).get("risk_count", 0),
        })

        all_evidence.extend(
            build_evidence_from_rule_tool(rule_result)
        )

        # Step 2: 动态路由
        route = route_after_rule_audit(
            customer=customer,
            evidence=all_evidence,
        )

        plan.append({
            "step": 2,
            "task": "dynamic_route",
            "reason": route["reason"],
            "route": route["route"],
            "next_tools": route["next_tools"],
        })

        # 当前尚未接入真实语义模型/企业工具
        if route["route"] == "semantic_review_required":
            final_status = "pending_semantic_review"
        elif route["route"] == "enterprise_verification_required":
            final_status = "pending_enterprise_verification"
        else:
            final_status = "completed"

        report = build_customer_report(
            customer=customer,
            evidence=all_evidence,
            tool_trace=tool_trace,
        )

        # 对需要后续工具的案例，不把当前规则结果伪装成最终自动判决
        if final_status != "completed":
            report["audit_result"] = "needs_further_review"
            report["manual_review_required"] = True
            report["conclusion"] = (
                "规则层发现潜在风险，但该问题需要语义理解或事实核验；"
                "当前版本尚未接入对应工具，暂不做最终自动结论。"
            )

        return {
            "agent_name": "CustomerAuditAgent",
            "agent_version": "v2",
            "execution_status": final_status,
            "plan": plan,
            "route": route,
            "report": report,
        }
