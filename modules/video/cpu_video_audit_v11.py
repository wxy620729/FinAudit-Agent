from __future__ import annotations

from pathlib import Path

import cv2

from modules.video.cpu_video_audit import (
    CPUVideoAuditTool,
    save_result_json,
)


def _unicode_safe_imwrite(
    path: str | Path,
    image,
) -> bool:
    path = Path(path)
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    ok, encoded = cv2.imencode(
        ".jpg",
        image,
    )

    if not ok:
        return False

    encoded.tofile(
        str(path)
    )
    return True


class CPUVideoAuditToolV11(
    CPUVideoAuditTool
):
    """
    CPU 视频审核 MVP v1.1（证据图清洁版）

    相比上一版：
    - 保留人脸框；
    - 不再在图片顶部额外写红色英文诊断文字；
    - 异常名称、时间、人数、模糊分数由报告/前端显示。
    """

    name = "cpu_video_audit_v1.1"

    def _capture_frame(
        self,
        video_path: str | Path,
        timestamp: float,
    ):
        cap = cv2.VideoCapture(
            str(video_path)
        )

        if not cap.isOpened():
            return None

        cap.set(
            cv2.CAP_PROP_POS_MSEC,
            float(timestamp) * 1000.0,
        )

        ok, frame = cap.read()
        cap.release()

        if not ok:
            return None

        return frame

    def _annotate_event(
        self,
        frame,
        event_type: str,
    ):
        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY,
        )

        faces = self.face_detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40),
        )

        blur_score = (
            self._face_blur_score(
                gray,
                faces,
            )
        )

        # 只保留绿色检测框，不再额外叠加红色英文文字。
        if event_type in {
            "multiple_faces",
            "face_blurry",
        }:
            for x, y, w, h in faces:
                cv2.rectangle(
                    frame,
                    (
                        int(x),
                        int(y),
                    ),
                    (
                        int(x + w),
                        int(y + h),
                    ),
                    (0, 180, 0),
                    2,
                )

        return (
            frame,
            int(len(faces)),
            (
                round(
                    float(blur_score),
                    2,
                )
                if blur_score
                is not None
                else None
            ),
        )

    def run(
        self,
        video_path: str | Path,
        evidence_dir: str | Path = (
            "outputs/video_evidence"
        ),
    ) -> dict:
        result = super().run(
            video_path
        )

        result["tool_name"] = self.name

        if (
            result.get("status")
            != "success"
        ):
            return result

        evidence_dir = Path(
            evidence_dir
        )
        evidence_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        events = result[
            "result"
        ]["events"]

        for index, event in enumerate(
            events,
            start=1,
        ):
            start = float(
                event["start_time"]
            )
            end = float(
                event["end_time"]
            )

            timestamp = (
                start + end
            ) / 2.0

            frame = self._capture_frame(
                video_path,
                timestamp,
            )

            if frame is None:
                event[
                    "evidence_status"
                ] = "capture_failed"
                event[
                    "evidence_image"
                ] = None
                continue

            (
                annotated,
                face_count,
                blur_score,
            ) = self._annotate_event(
                frame,
                event["type"],
            )

            safe_type = (
                event["type"]
                .replace(
                    "/",
                    "_",
                )
            )

            filename = (
                f"{index:02d}_"
                f"{safe_type}_"
                f"{timestamp:.1f}s.jpg"
            )

            output_path = (
                evidence_dir
                / filename
            )

            saved = (
                _unicode_safe_imwrite(
                    output_path,
                    annotated,
                )
            )

            event[
                "evidence_status"
            ] = (
                "saved"
                if saved
                else "save_failed"
            )
            event[
                "evidence_timestamp"
            ] = round(
                timestamp,
                2,
            )
            event[
                "evidence_image"
            ] = (
                str(output_path)
                if saved
                else None
            )
            event[
                "evidence_face_count"
            ] = face_count
            event[
                "evidence_blur_score"
            ] = blur_score

        result["result"][
            "evidence_dir"
        ] = str(
            evidence_dir
        )

        result["result"][
            "evidence_image_count"
        ] = sum(
            1
            for event in events
            if event.get(
                "evidence_status"
            ) == "saved"
        )

        return result
