from __future__ import annotations

import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

import cv2


@dataclass
class SampleRecord:
    timestamp: float
    face_count: int
    blur_score: float | None


def _prepare_haar_cascade() -> Path:
    """
    OpenCV 在部分 Windows 环境下无法从包含中文字符的路径加载 XML。
    因此将 haarcascade XML 自动复制到系统临时目录中的 ASCII 路径再加载。
    """
    source = (
        Path(cv2.data.haarcascades)
        / "haarcascade_frontalface_default.xml"
    )

    if not source.exists():
        raise RuntimeError(
            f"OpenCV 自带 Haar 模型不存在: {source}"
        )

    target_dir = (
        Path(tempfile.gettempdir())
        / "fin_audit_cv_models"
    )
    target_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    target = (
        target_dir
        / "haarcascade_frontalface_default.xml"
    )

    if (
        not target.exists()
        or target.stat().st_size != source.stat().st_size
    ):
        shutil.copyfile(
            str(source),
            str(target),
        )

    return target


def _aggregate_boolean_events(
    samples,
    predicate,
    event_type,
    min_duration,
    sample_interval,
    message,
):
    events = []
    start = None
    last = None

    for sample in samples:
        hit = predicate(sample)

        if hit and start is None:
            start = sample.timestamp
            last = sample.timestamp
        elif hit:
            last = sample.timestamp
        elif start is not None:
            end = (last or start) + sample_interval
            duration = max(0.0, end - start)

            if duration >= min_duration:
                events.append({
                    "type": event_type,
                    "start_time": round(start, 2),
                    "end_time": round(end, 2),
                    "duration": round(duration, 2),
                    "message": message,
                })

            start = None
            last = None

    if start is not None:
        end = (last or start) + sample_interval
        duration = max(0.0, end - start)

        if duration >= min_duration:
            events.append({
                "type": event_type,
                "start_time": round(start, 2),
                "end_time": round(end, 2),
                "duration": round(duration, 2),
                "message": message,
            })

    return events


class CPUVideoAuditTool:
    name = "cpu_video_audit_v1"

    def __init__(
        self,
        sample_fps=2.0,
        absence_min_duration=2.0,
        multiple_faces_min_duration=1.0,
        blur_min_duration=2.0,
        blur_threshold=80.0,
    ):
        self.sample_fps = max(
            0.5,
            float(sample_fps),
        )
        self.absence_min_duration = float(
            absence_min_duration
        )
        self.multiple_faces_min_duration = float(
            multiple_faces_min_duration
        )
        self.blur_min_duration = float(
            blur_min_duration
        )
        self.blur_threshold = float(
            blur_threshold
        )

        cascade_path = _prepare_haar_cascade()

        self.face_detector = (
            cv2.CascadeClassifier(
                str(cascade_path)
            )
        )

        if self.face_detector.empty():
            raise RuntimeError(
                "无法加载 OpenCV 人脸检测器。"
                f"临时模型路径: {cascade_path}"
            )

        self.cascade_path = str(
            cascade_path
        )

    @staticmethod
    def _face_blur_score(
        gray,
        faces,
    ):
        if len(faces) == 0:
            return None

        largest = max(
            faces,
            key=lambda x: int(x[2]) * int(x[3]),
        )

        x, y, w, h = [
            int(v) for v in largest
        ]

        roi = gray[
            max(0, y):max(0, y) + h,
            max(0, x):max(0, x) + w,
        ]

        if roi.size == 0:
            return None

        return float(
            cv2.Laplacian(
                roi,
                cv2.CV_64F,
            ).var()
        )

    def run(
        self,
        video_path,
    ):
        video_path = Path(video_path)

        if not video_path.exists():
            return {
                "tool_name": self.name,
                "status": "file_not_found",
                "video_path": str(video_path),
                "message": "视频文件不存在。",
                "result": None,
            }

        cap = cv2.VideoCapture(
            str(video_path)
        )

        if not cap.isOpened():
            return {
                "tool_name": self.name,
                "status": "video_open_failed",
                "video_path": str(video_path),
                "message": (
                    "OpenCV 无法打开该视频。"
                    "如果视频路径也包含特殊字符，"
                    "请先将视频改成 test.mp4 并放入 data/test_videos。"
                ),
                "result": None,
            }

        fps = float(
            cap.get(cv2.CAP_PROP_FPS)
            or 0.0
        )
        frame_count = int(
            cap.get(cv2.CAP_PROP_FRAME_COUNT)
            or 0
        )
        width = int(
            cap.get(cv2.CAP_PROP_FRAME_WIDTH)
            or 0
        )
        height = int(
            cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            or 0
        )

        duration = (
            frame_count / fps
            if fps > 0
            else 0.0
        )

        if fps <= 0:
            cap.release()
            return {
                "tool_name": self.name,
                "status": "invalid_video_metadata",
                "video_path": str(video_path),
                "message": "无法取得有效 FPS。",
                "result": None,
            }

        frame_step = max(
            1,
            int(
                round(
                    fps
                    / self.sample_fps
                )
            ),
        )

        effective_sample_fps = (
            fps / frame_step
        )
        sample_interval = (
            1.0
            / effective_sample_fps
        )

        samples = []
        frame_index = 0

        while True:
            ok, frame = cap.read()

            if not ok:
                break

            if frame_index % frame_step != 0:
                frame_index += 1
                continue

            timestamp = (
                frame_index / fps
            )

            gray = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2GRAY,
            )

            faces = (
                self.face_detector.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(40, 40),
                )
            )

            blur_score = (
                self._face_blur_score(
                    gray,
                    faces,
                )
            )

            samples.append(
                SampleRecord(
                    timestamp=float(
                        timestamp
                    ),
                    face_count=int(
                        len(faces)
                    ),
                    blur_score=(
                        round(
                            blur_score,
                            2,
                        )
                        if blur_score
                        is not None
                        else None
                    ),
                )
            )

            frame_index += 1

        cap.release()

        if not samples:
            return {
                "tool_name": self.name,
                "status": "no_samples",
                "video_path": str(video_path),
                "message": "视频没有产生有效采样帧。",
                "result": None,
            }

        no_face_samples = sum(
            s.face_count == 0
            for s in samples
        )
        one_face_samples = sum(
            s.face_count == 1
            for s in samples
        )
        multi_face_samples = sum(
            s.face_count >= 2
            for s in samples
        )
        blur_samples = sum(
            (
                s.blur_score is not None
                and s.blur_score
                < self.blur_threshold
            )
            for s in samples
        )

        events = []

        events.extend(
            _aggregate_boolean_events(
                samples,
                lambda s: (
                    s.face_count == 0
                ),
                "face_absent",
                self.absence_min_duration,
                sample_interval,
                (
                    "连续一段时间未检测到人脸，"
                    "可能存在客户离开或人脸检测失败。"
                ),
            )
        )

        events.extend(
            _aggregate_boolean_events(
                samples,
                lambda s: (
                    s.face_count >= 2
                ),
                "multiple_faces",
                self.multiple_faces_min_duration,
                sample_interval,
                (
                    "连续检测到两张及以上人脸，"
                    "可能存在多人出镜。"
                ),
            )
        )

        events.extend(
            _aggregate_boolean_events(
                samples,
                lambda s: (
                    s.blur_score is not None
                    and s.blur_score
                    < self.blur_threshold
                ),
                "face_blurry",
                self.blur_min_duration,
                sample_interval,
                (
                    "人脸区域持续清晰度较低，"
                    "可能存在画面模糊。"
                ),
            )
        )

        events.sort(
            key=lambda e: (
                e["start_time"],
                e["type"],
            )
        )

        risk_types = sorted(
            {
                event["type"]
                for event in events
            }
        )

        audit_result = (
            "manual_review"
            if events
            else "pass"
        )

        return {
            "tool_name": self.name,
            "status": "success",
            "video_path": str(
                video_path
            ),
            "detector_model_path": (
                self.cascade_path
            ),
            "result": {
                "audit_result": (
                    audit_result
                ),
                "video_metadata": {
                    "fps": round(
                        fps,
                        3,
                    ),
                    "frame_count": (
                        frame_count
                    ),
                    "width": width,
                    "height": height,
                    "duration": round(
                        duration,
                        2,
                    ),
                    "sample_fps": round(
                        effective_sample_fps,
                        3,
                    ),
                    "sample_count": (
                        len(samples)
                    ),
                },
                "summary": {
                    "no_face_samples": (
                        no_face_samples
                    ),
                    "single_face_samples": (
                        one_face_samples
                    ),
                    "multiple_face_samples": (
                        multi_face_samples
                    ),
                    "blurry_face_samples": (
                        blur_samples
                    ),
                    "event_count": (
                        len(events)
                    ),
                    "risk_types": (
                        risk_types
                    ),
                },
                "thresholds": {
                    "absence_min_duration": (
                        self.absence_min_duration
                    ),
                    "multiple_faces_min_duration": (
                        self.multiple_faces_min_duration
                    ),
                    "blur_min_duration": (
                        self.blur_min_duration
                    ),
                    "blur_threshold": (
                        self.blur_threshold
                    ),
                },
                "events": events,
            },
        }


def save_result_json(
    result,
    output_path,
):
    output_path = Path(
        output_path
    )
    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    return output_path
