from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from modules.report.pdf_report import (
    build_case_report_pdf,
)


router = APIRouter(
    prefix="/report",
    tags=["case-report"],
)

REPORT_DIR = Path(
    "outputs/case_reports"
)


@router.get("/case/{report_id}/pdf")
def download_case_report_pdf(
    report_id: str,
):
    json_path = (
        REPORT_DIR
        / f"{report_id}.json"
    )

    if not json_path.exists():
        raise HTTPException(
            status_code=404,
            detail="未找到该审核报告。",
        )

    report = json.loads(
        json_path.read_text(
            encoding="utf-8"
        )
    )

    pdf_path = (
        REPORT_DIR
        / f"{report_id}.pdf"
    )

    build_case_report_pdf(
        report=report,
        report_id=report_id,
        output_path=pdf_path,
    )

    return FileResponse(
        path=str(pdf_path),
        media_type="application/pdf",
        filename=(
            f"FinAudit_Report_{report_id}.pdf"
        ),
    )
