from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from modules.video.cpu_video_audit_v11 import CPUVideoAuditToolV11
from modules.video.cpu_video_audit import save_result_json


router = APIRouter(
    prefix="/audit",
    tags=["video-audit"],
)

UPLOAD_DIR = Path("outputs/video_uploads")
RESULT_DIR = Path("outputs/video_results")
EVIDENCE_ROOT = Path("outputs/video_evidence_api")

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
RESULT_DIR.mkdir(parents=True, exist_ok=True)
EVIDENCE_ROOT.mkdir(parents=True, exist_ok=True)

ALLOWED_SUFFIXES = {
    ".mp4",
    ".avi",
    ".mov",
    ".mkv",
    ".wmv",
    ".m4v",
}

video_tool = CPUVideoAuditToolV11()


@router.post("/video")
async def audit_video(
    file: UploadFile = File(...),
):
    """
    上传一个视频并执行 CPU 视频审核 MVP v1.1。

    当前能力：
    - 无人脸 / 客户离开
    - 多人出镜
    - 人脸区域模糊
    - 异常时间段
    - 证据截图
    """

    original_name = (
        file.filename
        or "uploaded_video.mp4"
    )

    suffix = Path(
        original_name
    ).suffix.lower()

    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(
            status_code=400,
            detail=(
                "不支持的视频格式。"
                "当前支持 mp4/avi/mov/mkv/wmv/m4v。"
            ),
        )

    task_id = uuid.uuid4().hex[:12]

    safe_video_path = (
        UPLOAD_DIR
        / f"{task_id}{suffix}"
    )

    try:
        with safe_video_path.open(
            "wb"
        ) as buffer:
            shutil.copyfileobj(
                file.file,
                buffer,
            )
    finally:
        await file.close()

    if (
        not safe_video_path.exists()
        or safe_video_path.stat().st_size == 0
    ):
        raise HTTPException(
            status_code=400,
            detail="上传的视频为空。",
        )

    evidence_dir = (
        EVIDENCE_ROOT
        / task_id
    )

    result = video_tool.run(
        video_path=safe_video_path,
        evidence_dir=evidence_dir,
    )

    if result.get("status") != "success":
        raise HTTPException(
            status_code=422,
            detail={
                "status": result.get(
                    "status"
                ),
                "message": result.get(
                    "message"
                ),
            },
        )

    result["task_id"] = task_id
    result["original_filename"] = (
        original_name
    )
    result["uploaded_video_path"] = str(
        safe_video_path
    )

    result_json = (
        RESULT_DIR
        / f"{task_id}.json"
    )

    save_result_json(
        result,
        result_json,
    )

    result["result_json_path"] = str(
        result_json
    )

    return result


@router.get("/video/result/{task_id}")
def get_video_result(
    task_id: str,
):
    result_json = (
        RESULT_DIR
        / f"{task_id}.json"
    )

    if not result_json.exists():
        raise HTTPException(
            status_code=404,
            detail="未找到该审核任务。",
        )

    import json

    return json.loads(
        result_json.read_text(
            encoding="utf-8"
        )
    )
