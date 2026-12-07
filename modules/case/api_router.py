from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from modules.case.case_audit import CaseAuditService


router = APIRouter(
    prefix="/audit",
    tags=["case-audit"],
)

service = CaseAuditService()


class CaseAuditRequest(BaseModel):
    occupation: str
    company: str
    address: str
    video_task_id: str


@router.post("/case")
def audit_case(
    data: CaseAuditRequest,
):
    customer = {
        "occupation": data.occupation,
        "company": data.company,
        "address": data.address,
    }

    try:
        return service.run(
            customer=customer,
            video_task_id=data.video_task_id,
        )

    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )
