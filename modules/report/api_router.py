from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from modules.case.case_audit import CaseAuditService
from modules.report.case_report import CaseReportBuilder


router = APIRouter(
    prefix="/report",
    tags=["case-report"],
)

case_service = CaseAuditService()
report_builder = CaseReportBuilder()


class CaseReportRequest(BaseModel):
    occupation: str
    company: str
    address: str
    video_task_id: str


@router.post("/case")
def create_case_report(
    data: CaseReportRequest,
):
    customer = {
        "occupation": data.occupation,
        "company": data.company,
        "address": data.address,
    }

    try:
        case_result = case_service.run(
            customer=customer,
            video_task_id=data.video_task_id,
        )
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

    report = report_builder.build(
        case_result
    )

    report_id = uuid.uuid4().hex[:12]

    paths = report_builder.save(
        report=report,
        report_id=report_id,
    )

    return {
        "status": "success",
        "report_id": report_id,
        "report": report,
        "files": paths,
    }
