from modules.customer.tools import RuleAuditTool
from modules.customer.llm_semantic_tool import LLMSemanticAuditTool
from modules.customer.enterprise_query_tool import EnterpriseQueryTool
from modules.agent.evidence import build_evidence_from_rule_tool
from modules.agent.report import build_customer_report
from modules.agent.router import route_after_rule_audit


class CustomerAuditAgentV22:
    """
    客户信息审核 Agent v2.2

    相比 v2.1：
    - semantic_review_required:
        真正调用 LLMSemanticAuditTool
    - enterprise_verification_required:
        真正调用 EnterpriseQueryTool

    当前默认：
    - llm_provider = None
    - enterprise_provider = None

    因此会真实调用 Tool，但在 Provider 未配置时明确暂停。
    """

    def __init__(
        self,
        llm_provider=None,
        enterprise_provider=None,
    ):
        self.rule_tool = RuleAuditTool()
        self.llm_tool = LLMSemanticAuditTool(
            provider=llm_provider
        )
        self.enterprise_tool = EnterpriseQueryTool(
            provider=enterprise_provider
        )

    def _semantic_result_to_evidence(
        self,
        semantic_result: dict,
    ) -> list[dict]:
        evidence = []

        if not semantic_result:
            return evidence

        for index, risk in enumerate(
            semantic_result.get("semantic_risks", []),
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

    def _enterprise_result_to_evidence(
        self,
        enterprise_result: dict,
    ) -> list[dict]:
        if not enterprise_result:
            return []

        return [{
            "evidence_id": "enterprise-001",
            "source_tool": "enterprise_query",
            "evidence_type": "enterprise_facts",
            "risk_level": "low",
            "message": (
                f"企业核验结果："
                f"official_name={enterprise_result.get('official_name')}, "
                f"industry={enterprise_result.get('industry')}, "
                f"registered_status={enterprise_result.get('registered_status')}"
            ),
            "suggestion": (
                "将企业正式名称、行业和经营范围交由语义审核模块进行进一步判断"
            ),
            "confidence": enterprise_result.get(
                "confidence",
                0.0,
            ),
            "original_value": enterprise_result.get(
                "query_name"
            ),
            "normalized_value": enterprise_result.get(
                "official_name"
            ),
        }]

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
        all_evidence.extend(rule_evidence)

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

        # A. 规则即可完成
        if route["route"] == "finalize_rule_result":
            report = build_customer_report(
                customer=customer,
                evidence=all_evidence,
                tool_trace=tool_trace,
            )

            return {
                "agent_name": "CustomerAuditAgent",
                "agent_version": "v2.2",
                "execution_status": "completed",
                "plan": plan,
                "route": route,
                "report": report,
            }

        # B. 直接进入 LLM 语义审核
        if route["route"] == "semantic_review_required":
            plan.append({
                "step": 3,
                "task": "llm_semantic_audit",
                "reason": "规则不足以完成语义判断，调用 LLM 语义审核 Tool",
            })

            llm_result = self.llm_tool.run(
                customer=customer,
                rule_evidence=rule_evidence,
            )

            tool_trace.append({
                "step": 3,
                "tool_name": llm_result.get("tool_name"),
                "status": llm_result.get("status"),
                "model_configured": llm_result.get(
                    "model_configured"
                ),
            })

            if llm_result.get("status") != "success":
                report = build_customer_report(
                    customer=customer,
                    evidence=all_evidence,
                    tool_trace=tool_trace,
                )
                report["audit_result"] = "needs_further_review"
                report["manual_review_required"] = True
                report["conclusion"] = (
                    "已调用 LLMSemanticAuditTool，"
                    "但当前未配置真实大语言模型，"
                    "暂不生成最终自动语义结论。"
                )

                return {
                    "agent_name": "CustomerAuditAgent",
                    "agent_version": "v2.2",
                    "execution_status": "pending_model_configuration",
                    "plan": plan,
                    "route": route,
                    "llm_tool_result": llm_result,
                    "report": report,
                }

            semantic_evidence = (
                self._semantic_result_to_evidence(
                    llm_result.get("result")
                )
            )
            all_evidence.extend(semantic_evidence)

            report = build_customer_report(
                customer=customer,
                evidence=all_evidence,
                tool_trace=tool_trace,
            )

            return {
                "agent_name": "CustomerAuditAgent",
                "agent_version": "v2.2",
                "execution_status": "completed",
                "plan": plan,
                "route": route,
                "llm_tool_result": llm_result,
                "report": report,
            }

        # C. 企业核验 → 再进入 LLM 语义审核
        if route["route"] == "enterprise_verification_required":
            plan.append({
                "step": 3,
                "task": "enterprise_query",
                "reason": (
                    "先核验企业正式名称、行业及经营范围，"
                    "再将企业事实交给语义模型"
                ),
            })

            enterprise_result = self.enterprise_tool.run(
                customer.get("company", "")
            )

            tool_trace.append({
                "step": 3,
                "tool_name": enterprise_result.get(
                    "tool_name"
                ),
                "status": enterprise_result.get(
                    "status"
                ),
                "provider_configured": (
                    enterprise_result.get(
                        "provider_configured"
                    )
                ),
            })

            if (
                enterprise_result.get("status")
                != "success"
            ):
                report = build_customer_report(
                    customer=customer,
                    evidence=all_evidence,
                    tool_trace=tool_trace,
                )
                report["audit_result"] = "needs_further_review"
                report["manual_review_required"] = True
                report["conclusion"] = (
                    "已进入企业事实核验流程，"
                    "但当前尚未配置真实企业信息查询 Provider，"
                    "因此无法继续执行企业事实增强后的语义审核。"
                )

                return {
                    "agent_name": "CustomerAuditAgent",
                    "agent_version": "v2.2",
                    "execution_status": "pending_enterprise_provider",
                    "plan": plan,
                    "route": route,
                    "enterprise_tool_result": enterprise_result,
                    "report": report,
                }

            # 企业 Provider 可用时，生成企业 Evidence
            enterprise_data = enterprise_result.get(
                "result"
            )

            enterprise_evidence = (
                self._enterprise_result_to_evidence(
                    enterprise_data
                )
            )

            all_evidence.extend(
                enterprise_evidence
            )

            # Step 4: 企业事实 + 规则证据 → LLM
            plan.append({
                "step": 4,
                "task": "llm_semantic_audit",
                "reason": (
                    "基于规则证据与企业事实，"
                    "进一步判断职业—单位关系"
                ),
            })

            llm_result = self.llm_tool.run(
                customer=customer,
                rule_evidence=rule_evidence,
                enterprise_evidence=enterprise_data,
            )

            tool_trace.append({
                "step": 4,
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

            if llm_result.get("status") != "success":
                report = build_customer_report(
                    customer=customer,
                    evidence=all_evidence,
                    tool_trace=tool_trace,
                )
                report["audit_result"] = "needs_further_review"
                report["manual_review_required"] = True
                report["conclusion"] = (
                    "企业事实核验已完成，"
                    "但真实大语言模型尚未配置，"
                    "暂不生成最终跨字段语义结论。"
                )

                return {
                    "agent_name": "CustomerAuditAgent",
                    "agent_version": "v2.2",
                    "execution_status": "pending_model_configuration",
                    "plan": plan,
                    "route": route,
                    "enterprise_tool_result": enterprise_result,
                    "llm_tool_result": llm_result,
                    "report": report,
                }

            semantic_evidence = (
                self._semantic_result_to_evidence(
                    llm_result.get("result")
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
                "agent_version": "v2.2",
                "execution_status": "completed",
                "plan": plan,
                "route": route,
                "enterprise_tool_result": enterprise_result,
                "llm_tool_result": llm_result,
                "report": report,
            }

        raise RuntimeError(
            f"未知路由: {route['route']}"
        )
