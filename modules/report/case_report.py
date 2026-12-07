from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


REPORT_DIR = Path("outputs/case_reports")


class CaseReportBuilder:
    """
    统一审核报告 v1

    输入：
    CaseAuditService 的整单审核结果

    输出：
    - 精简结构化报告 JSON
    - Markdown 报告文件
    """

    name = "case_report_v1"

    @staticmethod
    def _decision_cn(value: str) -> str:
        mapping = {
            "pass": "通过",
            "manual_review": "人工复核",
        }
        return mapping.get(value, value)

    @staticmethod
    def _risk_cn(value: str) -> str:
        mapping = {
            "low": "低风险",
            "medium": "中风险",
            "high": "高风险",
            "none": "无明显风险",
        }
        return mapping.get(value, value)

    @staticmethod
    def _video_type_cn(value: str) -> str:
        mapping = {
            "face_absent": "客户离开画面 / 未检测到人脸",
            "multiple_faces": "多人出镜",
            "face_blurry": "人脸区域模糊",
        }
        return mapping.get(value, value)

    def build(self, case_result: dict) -> dict:
        if case_result.get("status") != "success":
            raise ValueError("整单审核结果状态不是 success。")

        summary = case_result.get("summary", {})

        customer_audit = case_result.get(
            "customer_audit",
            {},
        )
        customer_report = customer_audit.get(
            "report",
            {},
        )

        customer_snapshot = customer_report.get(
            "customer_snapshot",
            {},
        )

        customer_evidence = customer_report.get(
            "evidence",
            [],
        )

        customer_findings = []

        for item in customer_evidence:
            customer_findings.append({
                "risk_type": item.get(
                    "evidence_type",
                    "customer_risk",
                ),
                "risk_level": item.get(
                    "risk_level",
                    "unknown",
                ),
                "message": item.get(
                    "message",
                    "",
                ),
                "suggestion": item.get(
                    "suggestion",
                    "",
                ),
                "confidence": item.get(
                    "confidence",
                    None,
                ),
                "source_tool": item.get(
                    "source_tool",
                    "",
                ),
            })

        video_audit = case_result.get(
            "video_audit",
            {},
        )
        video_payload = video_audit.get(
            "result",
            {},
        )
        events = video_payload.get(
            "events",
            [],
        )

        video_findings = []

        for event in events:
            video_findings.append({
                "risk_type": event.get(
                    "type",
                    "",
                ),
                "risk_name": self._video_type_cn(
                    event.get("type", "")
                ),
                "start_time": event.get(
                    "start_time",
                    None,
                ),
                "end_time": event.get(
                    "end_time",
                    None,
                ),
                "duration": event.get(
                    "duration",
                    None,
                ),
                "message": event.get(
                    "message",
                    "",
                ),
                "evidence_image": event.get(
                    "evidence_image",
                    None,
                ),
                "evidence_face_count": event.get(
                    "evidence_face_count",
                    None,
                ),
                "evidence_blur_score": event.get(
                    "evidence_blur_score",
                    None,
                ),
            })

        pending_reasons = summary.get(
            "pending_reasons",
            [],
        )

        recommendations = []

        for reason in pending_reasons:
            if "企业事实核验" in reason:
                recommendations.append(
                    "补充企业正式名称、行业及经营范围核验。"
                )
            elif "客户资料存在风险" in reason:
                recommendations.append(
                    "对客户资料风险项进行人工复核并补充佐证。"
                )
            elif "视频审核发现异常" in reason:
                recommendations.append(
                    "对视频异常时间段及证据截图进行人工复核。"
                )

        # 去重但保留顺序
        recommendations = list(
            dict.fromkeys(recommendations)
        )

        generated_at = datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        report = {
            "report_name": self.name,
            "generated_at": generated_at,
            "audit_conclusion": {
                "decision": case_result.get(
                    "overall_decision",
                    "",
                ),
                "decision_cn": self._decision_cn(
                    case_result.get(
                        "overall_decision",
                        "",
                    )
                ),
                "risk_level": case_result.get(
                    "overall_risk_level",
                    "",
                ),
                "risk_level_cn": self._risk_cn(
                    case_result.get(
                        "overall_risk_level",
                        "",
                    )
                ),
            },
            "customer": {
                "snapshot": customer_snapshot,
                "risk_count": summary.get(
                    "customer_risk_count",
                    0,
                ),
                "findings": customer_findings,
                "execution_status": customer_audit.get(
                    "execution_status",
                    "",
                ),
            },
            "video": {
                "task_id": video_audit.get(
                    "task_id",
                    "",
                ),
                "original_filename": video_audit.get(
                    "original_filename",
                    "",
                ),
                "event_count": summary.get(
                    "video_event_count",
                    0,
                ),
                "findings": video_findings,
            },
            "pending_reasons": pending_reasons,
            "recommendations": recommendations,
        }

        return report

    def save(
        self,
        report: dict,
        report_id: str,
    ) -> dict:
        REPORT_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        json_path = (
            REPORT_DIR
            / f"{report_id}.json"
        )
        md_path = (
            REPORT_DIR
            / f"{report_id}.md"
        )

        json_path.write_text(
            json.dumps(
                report,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        md = self.to_markdown(
            report
        )

        md_path.write_text(
            md,
            encoding="utf-8",
        )

        return {
            "json_path": str(json_path),
            "markdown_path": str(md_path),
        }

    def to_markdown(
        self,
        report: dict,
    ) -> str:
        conclusion = report[
            "audit_conclusion"
        ]
        customer = report["customer"]
        video = report["video"]

        lines = []

        lines.append(
            "# 证券业务智能审核报告"
        )
        lines.append("")
        lines.append(
            f"- 生成时间：{report['generated_at']}"
        )
        lines.append(
            f"- 审核结论：**{conclusion['decision_cn']}**"
        )
        lines.append(
            f"- 综合风险：**{conclusion['risk_level_cn']}**"
        )
        lines.append("")

        lines.append(
            "## 一、客户资料审核"
        )
        lines.append("")

        snapshot = customer.get(
            "snapshot",
            {},
        )

        lines.append(
            f"- 职业：{snapshot.get('occupation', '')}"
        )
        lines.append(
            f"- 单位：{snapshot.get('company', '')}"
        )
        lines.append(
            f"- 地址：{snapshot.get('address', '')}"
        )
        lines.append(
            f"- 风险项数量：{customer.get('risk_count', 0)}"
        )
        lines.append("")

        findings = customer.get(
            "findings",
            [],
        )

        if findings:
            for i, item in enumerate(
                findings,
                start=1,
            ):
                lines.append(
                    f"### 客户风险 {i}"
                )
                lines.append(
                    f"- 风险类型：{item.get('risk_type', '')}"
                )
                lines.append(
                    f"- 风险等级：{item.get('risk_level', '')}"
                )
                lines.append(
                    f"- 说明：{item.get('message', '')}"
                )
                lines.append(
                    f"- 建议：{item.get('suggestion', '')}"
                )
                lines.append("")
        else:
            lines.append(
                "未发现当前规则范围内的明显客户资料风险。"
            )
            lines.append("")

        lines.append(
            "## 二、视频审核"
        )
        lines.append("")
        lines.append(
            f"- 视频任务 ID：{video.get('task_id', '')}"
        )
        lines.append(
            f"- 视频文件：{video.get('original_filename', '')}"
        )
        lines.append(
            f"- 异常事件数量：{video.get('event_count', 0)}"
        )
        lines.append("")

        video_findings = video.get(
            "findings",
            [],
        )

        if video_findings:
            for i, item in enumerate(
                video_findings,
                start=1,
            ):
                lines.append(
                    f"### 视频风险 {i}"
                )
                lines.append(
                    f"- 类型：{item.get('risk_name', '')}"
                )
                lines.append(
                    f"- 时间：{item.get('start_time')}s ~ {item.get('end_time')}s"
                )
                lines.append(
                    f"- 持续：{item.get('duration')}s"
                )
                lines.append(
                    f"- 说明：{item.get('message', '')}"
                )
                lines.append(
                    f"- 证据图：{item.get('evidence_image')}"
                )
                lines.append("")
        else:
            lines.append(
                "未发现达到当前阈值的视频异常事件。"
            )
            lines.append("")

        lines.append(
            "## 三、待进一步核验事项"
        )
        lines.append("")

        pending = report.get(
            "pending_reasons",
            [],
        )

        if pending:
            for item in pending:
                lines.append(
                    f"- {item}"
                )
        else:
            lines.append(
                "- 无"
            )

        lines.append("")
        lines.append(
            "## 四、系统建议"
        )
        lines.append("")

        recommendations = report.get(
            "recommendations",
            [],
        )

        if recommendations:
            for item in recommendations:
                lines.append(
                    f"- {item}"
                )
        else:
            lines.append(
                "- 当前未生成额外建议。"
            )

        lines.append("")
        lines.append(
            "> 说明：当前版本为工程 MVP。"
            "未配置的真实大语言模型或企业信息 Provider "
            "不会被系统伪造为已完成核验。"
        )

        return "\n".join(lines)
