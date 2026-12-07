from modules.customer.tools import RuleAuditTool
from modules.customer.llm_semantic_tool import LLMSemanticAuditTool
from modules.agent.evidence import build_evidence_from_rule_tool
from modules.agent.report import build_customer_report
from modules.agent.router import route_after_rule_audit


class CustomerAuditAgentV21:
    """
    客户信息审核 Agent v2.1

    相比 v2：
    - v2 只会“规划” llm_semantic_audit；
    - v2.1 会在 semantic_review_required 路由中
      真正调用 LLMSemanticAuditTool。

    当前默认没有真实 LLM Provider，因此语义路由会返回：
        model_not_configured

    这不是错误，而是明确表示：
        Agent → Router → LLMSemanticAuditTool
    的工程链路已经打通，只差真实模型。
    """

    def __init__(self, llm_provider=None):
        self.rule_tool = RuleAuditTool()
        self.llm_tool = LLMSemanticAuditTool(
            provider=llm_provider
        )

    def _semantic_result_to_evidence(
        self,
        semantic_result: dict,
    ) -> list[dict]:
        """
        将真实 LLM 未来返回的 semantic_risks
        转成统一 Evidence。
        """
        evidence = []

        if not semantic_result:
            return evidence

        risks = semantic_result.get(
            "semantic_risks",
            []
        )

        for index, risk in enumerate(
            risks,
            start=1,
        ):
            evidence.append({
                "evidence_id": f"llm-{index:03d}",
                "source_tool": "llm_semantic_audit",
                "evidence_type": risk.get(
                    "type",
                    "semantic_risk",
                ),
                "risk_level": risk.get(
                    "level",
                    "low",
                ),
                "message": risk.get(
                    "message",
                    "",
                ),
                "suggestion": risk.get(
                    "reason",
                    "",
                ),
                "confidence": risk.get(
                    "confidence",
                    0.0,
                ),
                "original_value": None,
                "normalized_value": (
                    semantic_result.get(
                        "normalized_occupation"
                    )
                ),
            })

        return evidence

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

        rule_result = self.rule_tool.run(
            customer
        )

        tool_trace.append({
            "step": 1,
            "tool_name": rule_result.get(
                "tool_name"
            ),
            "status": rule_result.get(
                "status"
            ),
            "risk_count": (
                rule_result
                .get("result", {})
                .get("risk_count", 0)
            ),
        })

        rule_evidence = (
            build_evidence_from_rule_tool(
                rule_result
            )
        )

        all_evidence.extend(
            rule_evidence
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

        # 路由 A：规则即可完成
        if (
            route["route"]
            == "finalize_rule_result"
        ):
            report = build_customer_report(
                customer=customer,
                evidence=all_evidence,
                tool_trace=tool_trace,
            )

            return {
                "agent_name": "CustomerAuditAgent",
                "agent_version": "v2.1",
                "execution_status": "completed",
                "plan": plan,
                "route": route,
                "report": report,
            }

        # 路由 B：职业/语义问题
        if (
            route["route"]
            == "semantic_review_required"
        ):
            plan.append({
                "step": 3,
                "task": "llm_semantic_audit",
                "reason": (
                    "规则发现语义型或低置信度问题，"
                    "调用语义审核 Tool 进一步判断"
                ),
            })

            llm_result = self.llm_tool.run(
                customer=customer,
                rule_evidence=rule_evidence,
            )

            tool_trace.append({
                "step": 3,
                "tool_name": llm_result.get(
                    "tool_name"
                ),
                "status": llm_result.get(
                    "status"
                ),
                "model_configured": (
                    llm_result.get(
                        "model_configured"
                    )
                ),
            })

            # 当前没有真实模型
            if (
                llm_result.get("status")
                != "success"
            ):
                report = build_customer_report(
                    customer=customer,
                    evidence=all_evidence,
                    tool_trace=tool_trace,
                )

                report["audit_result"] = (
                    "needs_further_review"
                )
                report[
                    "manual_review_required"
                ] = True
                report["conclusion"] = (
                    "已进入语义审核流程，"
                    "但当前未配置真实大语言模型，"
                    "暂不生成最终自动语义结论。"
                )

                return {
                    "agent_name": (
                        "CustomerAuditAgent"
                    ),
                    "agent_version": "v2.1",
                    "execution_status": (
                        "pending_model_configuration"
                    ),
                    "plan": plan,
                    "route": route,
                    "llm_tool_result": (
                        llm_result
                    ),
                    "report": report,
                }

            # 未来真实模型配置后走这里
            semantic_evidence = (
                self._semantic_result_to_evidence(
                    llm_result.get(
                        "result"
                    )
                )
            )

            all_evidence.extend(
                semantic_evidence
            )

            report = build_customer_report(
                customer=customer,
                evidence=all_evidence,
                tool_trace=tool_trace,
            )

            return {
                "agent_name": "CustomerAuditAgent",
                "agent_version": "v2.1",
                "execution_status": "completed",
                "plan": plan,
                "route": route,
                "llm_tool_result": llm_result,
                "report": report,
            }

        # 路由 C：需要企业事实核验
        if (
            route["route"]
            == "enterprise_verification_required"
        ):
            plan.append({
                "step": 3,
                "task": "enterprise_query",
                "reason": (
                    "应先获取企业正式名称、行业或经营范围，"
                    "再把企业证据交给语义模型进行二次判断"
                ),
            })

            tool_trace.append({
                "step": 3,
                "tool_name": "enterprise_query",
                "status": (
                    "tool_not_implemented"
                ),
            })

            report = build_customer_report(
                customer=customer,
                evidence=all_evidence,
                tool_trace=tool_trace,
            )

            report["audit_result"] = (
                "needs_further_review"
            )
            report[
                "manual_review_required"
            ] = True
            report["conclusion"] = (
                "规则发现单位或跨字段潜在风险。"
                "当前应先进行企业事实核验，"
                "但 EnterpriseQueryTool 尚未接入，"
                "因此暂不生成最终自动结论。"
            )

            return {
                "agent_name": "CustomerAuditAgent",
                "agent_version": "v2.1",
                "execution_status": (
                    "pending_enterprise_tool"
                ),
                "plan": plan,
                "route": route,
                "report": report,
            }

        raise RuntimeError(
            f"未知路由: {route['route']}"
        )
