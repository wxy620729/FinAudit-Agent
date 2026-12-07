from __future__ import annotations

import json
from pathlib import Path

from modules.agent.customer_agent_v22 import CustomerAuditAgentV22


VIDEO_RESULT_DIR = Path("outputs/video_results")


class CaseAuditService:
    """
    统一业务审核 v1

    输入：
    - 客户信息
    - 已完成的视频审核 task_id

    输出：
    - 客户资料审核结果
    - 视频审核结果
    - 统一风险摘要
    - 整单审核状态

    当前版本不伪造未配置的 LLM / 企业查询结果。
    """

    name = "case_audit_v1"

    def __init__(self):
        self.customer_agent = CustomerAuditAgentV22()

    def _load_video_result(self, task_id: str) -> dict:
        result_path = VIDEO_RESULT_DIR / f"{task_id}.json"

        if not result_path.exists():
            raise FileNotFoundError(
                f"未找到视频审核结果: {result_path}"
            )

        return json.loads(
            result_path.read_text(
                encoding="utf-8"
            )
        )

    def run(
        self,
        customer: dict,
        video_task_id: str,
    ) -> dict:
        customer_result = self.customer_agent.run(
            customer
        )

        video_result = self._load_video_result(
            video_task_id
        )

        customer_report = customer_result.get(
            "report",
            {},
        )

        customer_audit_result = customer_report.get(
            "audit_result",
            "needs_further_review",
        )

        customer_risk_count = int(
            customer_report.get(
                "risk_count",
                0,
            )
            or 0
        )

        video_payload = video_result.get(
            "result",
            {},
        )

        video_audit_result = video_payload.get(
            "audit_result",
            "manual_review",
        )

        video_summary = video_payload.get(
            "summary",
            {},
        )

        video_event_count = int(
            video_summary.get(
                "event_count",
                0,
            )
            or 0
        )

        video_risk_types = video_summary.get(
            "risk_types",
            [],
        )

        pending_reasons = []

        execution_status = customer_result.get(
            "execution_status",
            ""
        )

        if execution_status == "pending_model_configuration":
            pending_reasons.append(
                "客户资料语义审核所需真实大语言模型尚未配置"
            )

        if execution_status == "pending_enterprise_provider":
            pending_reasons.append(
                "客户资料企业事实核验 Provider 尚未配置"
            )

        if customer_audit_result != "pass":
            pending_reasons.append(
                "客户资料存在风险项或需要进一步核验"
            )

        if video_audit_result != "pass":
            pending_reasons.append(
                "视频审核发现异常事件，需要人工复核"
            )

        if pending_reasons:
            overall_decision = "manual_review"
            overall_risk_level = (
                "high"
                if video_event_count >= 2
                else "medium"
            )
        else:
            overall_decision = "pass"
            overall_risk_level = "low"

        return {
            "service_name": self.name,
            "status": "success",
            "overall_decision": overall_decision,
            "overall_risk_level": overall_risk_level,
            "summary": {
                "customer_risk_count": customer_risk_count,
                "video_event_count": video_event_count,
                "video_risk_types": video_risk_types,
                "pending_reasons": pending_reasons,
            },
            "customer_audit": customer_result,
            "video_audit": video_result,
        }
