from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


# ---------------------------------------------------------------------
# 中文字体
# ---------------------------------------------------------------------
# 不把字体文件放进项目，而是优先使用本机已经安装的中文字体。
# Windows 比赛电脑通常会有 simhei.ttf / simkai.ttf / simfang.ttf。
# 也支持用环境变量 FINAUDIT_PDF_FONT 指定一个 TTF 文件。
# ---------------------------------------------------------------------

FONT_CN = "FinAuditChinese"
_FONT_PATH: str | None = None


def _font_candidates() -> list[Path]:
    items: list[Path] = []

    env_font = os.getenv(
        "FINAUDIT_PDF_FONT"
    )
    if env_font:
        items.append(Path(env_font))

    # Windows
    windows_fonts = [
        r"C:\Windows\Fonts\simhei.ttf",
        r"C:\Windows\Fonts\simkai.ttf",
        r"C:\Windows\Fonts\simfang.ttf",
        r"C:\Windows\Fonts\Deng.ttf",
        r"C:\Windows\Fonts\Dengb.ttf",
    ]
    items.extend(
        Path(p)
        for p in windows_fonts
    )

    # Linux / development environment fallbacks
    linux_fonts = [
        "/usr/share/fonts/truetype/arphic-gbsn00lp/gbsn00lp.ttf",
        "/usr/share/fonts/truetype/arphic-gkai00mp/gkai00mp.ttf",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    items.extend(
        Path(p)
        for p in linux_fonts
    )

    return items


def _register_chinese_font() -> str:
    global _FONT_PATH, FONT_CN

    for path in _font_candidates():
        if not path.exists():
            continue

        try:
            pdfmetrics.registerFont(
                TTFont(
                    FONT_CN,
                    str(path),
                )
            )
            _FONT_PATH = str(path)
            return FONT_CN
        except Exception:
            continue

    # 承办方标准环境为 Ubuntu。若系统未预装中文 TTF，
    # 使用 ReportLab 内置中文 CID 字体，避免应用在导入阶段失败。
    try:
        pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
        FONT_CN = "STSong-Light"
        _FONT_PATH = "ReportLab built-in CID font"
        return FONT_CN
    except Exception as exc:
        raise RuntimeError(
            "未找到可用中文字体，且 ReportLab CID 字体注册失败。"
        ) from exc


_register_chinese_font()


def get_pdf_font_info() -> dict:
    return {
        "font_name": FONT_CN,
        "font_path": _FONT_PATH,
    }


def _safe_text(value: Any) -> str:
    if value is None:
        return "-"
    return str(value)


def _resolve_evidence_path(
    value: str | None,
) -> Path | None:
    if not value:
        return None

    path = Path(value)
    if path.exists():
        return path

    normalized = str(value).replace(
        "\\",
        "/",
    )
    candidate = Path(normalized)

    if candidate.exists():
        return candidate

    return None


def _styles():
    base = getSampleStyleSheet()

    common = {
        "fontName": FONT_CN,
        "wordWrap": "CJK",
    }

    title = ParagraphStyle(
        "CNTitle",
        parent=base["Title"],
        fontSize=20,
        leading=28,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#13233A"),
        spaceAfter=10,
        **common,
    )

    subtitle = ParagraphStyle(
        "CNSubtitle",
        parent=base["Normal"],
        fontSize=9.5,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#667085"),
        spaceAfter=16,
        **common,
    )

    h1 = ParagraphStyle(
        "CNH1",
        parent=base["Heading1"],
        fontSize=14,
        leading=20,
        textColor=colors.HexColor("#123F75"),
        spaceBefore=10,
        spaceAfter=8,
        **common,
    )

    h2 = ParagraphStyle(
        "CNH2",
        parent=base["Heading2"],
        fontSize=11.5,
        leading=17,
        textColor=colors.HexColor("#172033"),
        spaceBefore=6,
        spaceAfter=5,
        **common,
    )

    body = ParagraphStyle(
        "CNBody",
        parent=base["BodyText"],
        fontSize=9.5,
        leading=15,
        textColor=colors.HexColor("#344054"),
        spaceAfter=4,
        **common,
    )

    small = ParagraphStyle(
        "CNSmall",
        parent=body,
        fontSize=8.3,
        leading=12,
        textColor=colors.HexColor("#667085"),
        **common,
    )

    risk = ParagraphStyle(
        "CNRisk",
        parent=body,
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#B42318"),
        **common,
    )

    return {
        "title": title,
        "subtitle": subtitle,
        "h1": h1,
        "h2": h2,
        "body": body,
        "small": small,
        "risk": risk,
    }


def _page_footer(
    canvas,
    doc,
):
    canvas.saveState()

    canvas.setStrokeColor(
        colors.HexColor("#E4E7EC")
    )
    canvas.line(
        18 * mm,
        14 * mm,
        A4[0] - 18 * mm,
        14 * mm,
    )

    canvas.setFont(
        FONT_CN,
        8,
    )
    canvas.setFillColor(
        colors.HexColor("#98A2B3")
    )

    canvas.drawString(
        18 * mm,
        9 * mm,
        "FinAudit Agent - 证券业务办理智能审核报告",
    )

    canvas.drawRightString(
        A4[0] - 18 * mm,
        9 * mm,
        f"第 {doc.page} 页",
    )

    canvas.restoreState()


def _standard_table_style():
    return TableStyle(
        [
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.6,
                colors.HexColor("#D0D5DD"),
            ),
            (
                "INNERGRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#EAECF0"),
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP",
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7,
            ),
        ]
    )


def build_case_report_pdf(
    report: dict,
    report_id: str,
    output_path: str | Path,
) -> Path:
    output_path = Path(
        output_path
    )
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    styles = _styles()

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="证券业务智能审核报告",
        author="FinAudit Agent",
    )

    story = []

    conclusion = report.get(
        "audit_conclusion",
        {},
    )
    customer = report.get(
        "customer",
        {},
    )
    video = report.get(
        "video",
        {},
    )

    story.append(
        Paragraph(
            "证券业务智能审核报告",
            styles["title"],
        )
    )

    story.append(
        Paragraph(
            (
                f"报告编号：{_safe_text(report_id)}"
                f"　|　生成时间："
                f"{_safe_text(report.get('generated_at'))}"
            ),
            styles["subtitle"],
        )
    )

    conclusion_table = Table(
        [
            [
                Paragraph(
                    "审核结论",
                    styles["small"],
                ),
                Paragraph(
                    _safe_text(
                        conclusion.get(
                            "decision_cn"
                        )
                    ),
                    styles["risk"],
                ),
                Paragraph(
                    "综合风险",
                    styles["small"],
                ),
                Paragraph(
                    _safe_text(
                        conclusion.get(
                            "risk_level_cn"
                        )
                    ),
                    styles["risk"],
                ),
            ]
        ],
        colWidths=[
            28 * mm,
            50 * mm,
            28 * mm,
            50 * mm,
        ],
    )
    conclusion_table.setStyle(
        _standard_table_style()
    )
    conclusion_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, -1),
                    colors.HexColor("#F8FAFC"),
                ),
            ]
        )
    )

    story.append(
        conclusion_table
    )
    story.append(
        Spacer(
            1,
            8 * mm,
        )
    )

    # -----------------------------------------------------------------
    # 客户资料
    # -----------------------------------------------------------------
    story.append(
        Paragraph(
            "一、客户资料审核",
            styles["h1"],
        )
    )

    snapshot = customer.get(
        "snapshot",
        {},
    )

    customer_table = Table(
        [
            [
                Paragraph(
                    "职业",
                    styles["small"],
                ),
                Paragraph(
                    _safe_text(
                        snapshot.get(
                            "occupation"
                        )
                    ),
                    styles["body"],
                ),
                Paragraph(
                    "单位",
                    styles["small"],
                ),
                Paragraph(
                    _safe_text(
                        snapshot.get(
                            "company"
                        )
                    ),
                    styles["body"],
                ),
            ],
            [
                Paragraph(
                    "联系地址",
                    styles["small"],
                ),
                Paragraph(
                    _safe_text(
                        snapshot.get(
                            "address"
                        )
                    ),
                    styles["body"],
                ),
                Paragraph(
                    "风险项数量",
                    styles["small"],
                ),
                Paragraph(
                    _safe_text(
                        customer.get(
                            "risk_count",
                            0,
                        )
                    ),
                    styles["body"],
                ),
            ],
        ],
        colWidths=[
            25 * mm,
            58 * mm,
            25 * mm,
            58 * mm,
        ],
    )

    customer_table.setStyle(
        _standard_table_style()
    )
    customer_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (0, -1),
                    colors.HexColor("#F8FAFC"),
                ),
                (
                    "BACKGROUND",
                    (2, 0),
                    (2, -1),
                    colors.HexColor("#F8FAFC"),
                ),
            ]
        )
    )

    story.append(
        customer_table
    )
    story.append(
        Spacer(
            1,
            4 * mm,
        )
    )

    findings = customer.get(
        "findings",
        [],
    )

    if findings:
        for index, item in enumerate(
            findings,
            start=1,
        ):
            block = [
                Paragraph(
                    f"客户风险 {index}",
                    styles["h2"],
                ),
                Paragraph(
                    (
                        "风险类型："
                        f"{_safe_text(item.get('risk_type'))}"
                    ),
                    styles["body"],
                ),
                Paragraph(
                    (
                        "风险等级："
                        f"{_safe_text(item.get('risk_level'))}"
                    ),
                    styles["body"],
                ),
                Paragraph(
                    (
                        "风险说明："
                        f"{_safe_text(item.get('message'))}"
                    ),
                    styles["body"],
                ),
                Paragraph(
                    (
                        "审核建议："
                        f"{_safe_text(item.get('suggestion'))}"
                    ),
                    styles["body"],
                ),
                Paragraph(
                    (
                        "置信度："
                        f"{_safe_text(item.get('confidence'))}"
                    ),
                    styles["small"],
                ),
            ]

            story.append(
                KeepTogether(
                    block
                )
            )
            story.append(
                Spacer(
                    1,
                    2 * mm,
                )
            )
    else:
        story.append(
            Paragraph(
                "未发现当前规则范围内的明显客户资料风险。",
                styles["body"],
            )
        )

    # -----------------------------------------------------------------
    # 视频审核
    # -----------------------------------------------------------------
    story.append(
        Paragraph(
            "二、视频过程审核",
            styles["h1"],
        )
    )

    story.append(
        Paragraph(
            (
                "视频任务 ID："
                f"{_safe_text(video.get('task_id'))}"
            ),
            styles["body"],
        )
    )

    story.append(
        Paragraph(
            (
                "异常事件数量："
                f"{_safe_text(video.get('event_count', 0))}"
            ),
            styles["body"],
        )
    )

    video_findings = video.get(
        "findings",
        [],
    )

    if video_findings:
        rows = [
            [
                Paragraph(
                    "序号",
                    styles["small"],
                ),
                Paragraph(
                    "异常类型",
                    styles["small"],
                ),
                Paragraph(
                    "时间段",
                    styles["small"],
                ),
                Paragraph(
                    "持续时间",
                    styles["small"],
                ),
            ]
        ]

        for index, item in enumerate(
            video_findings,
            start=1,
        ):
            rows.append(
                [
                    Paragraph(
                        str(index),
                        styles["body"],
                    ),
                    Paragraph(
                        _safe_text(
                            item.get(
                                "risk_name",
                                item.get(
                                    "risk_type"
                                ),
                            )
                        ),
                        styles["body"],
                    ),
                    Paragraph(
                        (
                            f"{_safe_text(item.get('start_time'))}s"
                            " - "
                            f"{_safe_text(item.get('end_time'))}s"
                        ),
                        styles["body"],
                    ),
                    Paragraph(
                        (
                            f"{_safe_text(item.get('duration'))}s"
                        ),
                        styles["body"],
                    ),
                ]
            )

        event_table = Table(
            rows,
            colWidths=[
                16 * mm,
                72 * mm,
                44 * mm,
                32 * mm,
            ],
            repeatRows=1,
        )

        event_table.setStyle(
            _standard_table_style()
        )
        event_table.setStyle(
            TableStyle(
                [
                    (
                        "BACKGROUND",
                        (0, 0),
                        (-1, 0),
                        colors.HexColor("#EEF4FB"),
                    ),
                ]
            )
        )

        story.append(
            event_table
        )
        story.append(
            Spacer(
                1,
                5 * mm,
            )
        )

        story.append(
            Paragraph(
                "异常证据截图",
                styles["h2"],
            )
        )

        for index, item in enumerate(
            video_findings,
            start=1,
        ):
            evidence_path = (
                _resolve_evidence_path(
                    item.get(
                        "evidence_image"
                    )
                )
            )

            info = [
                Paragraph(
                    (
                        f"证据 {index}："
                        f"{_safe_text(item.get('risk_name', item.get('risk_type')))}"
                    ),
                    styles["body"],
                ),
                Paragraph(
                    (
                        "异常时间："
                        f"{_safe_text(item.get('start_time'))}s"
                        " - "
                        f"{_safe_text(item.get('end_time'))}s"
                    ),
                    styles["small"],
                ),
            ]

            if evidence_path:
                image = Image(
                    str(evidence_path)
                )
                image._restrictSize(
                    145 * mm,
                    74 * mm,
                )
                info.append(
                    image
                )
            else:
                info.append(
                    Paragraph(
                        "证据截图文件未找到。",
                        styles["small"],
                    )
                )

            story.append(
                KeepTogether(
                    info
                )
            )
            story.append(
                Spacer(
                    1,
                    5 * mm,
                )
            )

    else:
        story.append(
            Paragraph(
                "未发现达到当前阈值的视频异常事件。",
                styles["body"],
            )
        )

    # -----------------------------------------------------------------
    # 待核验和建议
    # -----------------------------------------------------------------
    story.append(
        Paragraph(
            "三、待进一步核验事项",
            styles["h1"],
        )
    )

    pending = report.get(
        "pending_reasons",
        [],
    )

    if pending:
        for item in pending:
            story.append(
                Paragraph(
                    f"- {_safe_text(item)}",
                    styles["body"],
                )
            )
    else:
        story.append(
            Paragraph(
                "无。",
                styles["body"],
            )
        )

    story.append(
        Paragraph(
            "四、系统建议",
            styles["h1"],
        )
    )

    recommendations = report.get(
        "recommendations",
        [],
    )

    if recommendations:
        for item in recommendations:
            story.append(
                Paragraph(
                    f"- {_safe_text(item)}",
                    styles["body"],
                )
            )
    else:
        story.append(
            Paragraph(
                "当前未生成额外建议。",
                styles["body"],
            )
        )

    story.append(
        Spacer(
            1,
            5 * mm,
        )
    )

    story.append(
        Paragraph(
            (
                "说明：当前版本为工程 MVP。"
                "未配置的真实大语言模型或企业信息 Provider "
                "不会被系统伪造为已完成核验；"
                "相关事项将保留为待核验状态。"
            ),
            styles["small"],
        )
    )

    doc.build(
        story,
        onFirstPage=_page_footer,
        onLaterPages=_page_footer,
    )

    return output_path
