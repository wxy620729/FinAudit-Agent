from __future__ import annotations
import csv
import json
import time
from pathlib import Path

from modules.video.cpu_video_audit_v11 import CPUVideoAuditToolV11

DATASET_DIR = Path("data/video_eval")
OUTPUT_DIR = Path("outputs/video_evaluation")
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv"}

EXPECTED = {
    "normal": set(),
    "face_absent": {"face_absent"},
    "multiple_faces": {"multiple_faces"},
    "face_blurry": {"face_blurry"},
    "mixed": {"face_absent", "multiple_faces", "face_blurry"},
}

def get_videos(folder: Path):
    if not folder.exists():
        return []
    return sorted(
        p for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS
    )

def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    tool = CPUVideoAuditToolV11()

    rows = []
    total = success = strict_correct = 0
    elapsed_total = 0.0
    normal_total = normal_false_alarm = 0

    type_stats = {
        "face_absent": {"expected": 0, "hit": 0, "false_positive": 0},
        "multiple_faces": {"expected": 0, "hit": 0, "false_positive": 0},
        "face_blurry": {"expected": 0, "hit": 0, "false_positive": 0},
    }

    for category, expected_types in EXPECTED.items():
        videos = get_videos(DATASET_DIR / category)
        print("=" * 72)
        print(f"类别: {category} | 视频数: {len(videos)}")
        print("=" * 72)

        for video in videos:
            total += 1
            t0 = time.perf_counter()
            try:
                result = tool.run(
                    video_path=video,
                    evidence_dir=OUTPUT_DIR / "evidence" / category / video.stem,
                )
                elapsed = time.perf_counter() - t0
                elapsed_total += elapsed

                status = result.get("status", "unknown")
                if status == "success":
                    success += 1

                events = result.get("result", {}).get("events", [])
                detected_types = {e.get("type") for e in events if e.get("type")}
                missing = expected_types - detected_types
                unexpected = detected_types - expected_types

                strict_ok = status == "success" and not missing and not unexpected
                if strict_ok:
                    strict_correct += 1

                if category == "normal":
                    normal_total += 1
                    if detected_types:
                        normal_false_alarm += 1

                for risk_type, stat in type_stats.items():
                    if risk_type in expected_types:
                        stat["expected"] += 1
                        if risk_type in detected_types:
                            stat["hit"] += 1
                    elif risk_type in detected_types:
                        stat["false_positive"] += 1

                rows.append({
                    "category": category,
                    "file": str(video),
                    "status": status,
                    "expected_types": "|".join(sorted(expected_types)),
                    "detected_types": "|".join(sorted(detected_types)),
                    "missing_types": "|".join(sorted(missing)),
                    "unexpected_types": "|".join(sorted(unexpected)),
                    "strict_correct": strict_ok,
                    "event_count": len(events),
                    "processing_seconds": round(elapsed, 4),
                    "error": "",
                })

                print(
                    f"{video.name}: expected={sorted(expected_types)} "
                    f"detected={sorted(detected_types)} "
                    f"strict={strict_ok} time={elapsed:.2f}s"
                )
            except Exception as exc:
                elapsed = time.perf_counter() - t0
                elapsed_total += elapsed
                rows.append({
                    "category": category,
                    "file": str(video),
                    "status": "error",
                    "expected_types": "|".join(sorted(expected_types)),
                    "detected_types": "",
                    "missing_types": "|".join(sorted(expected_types)),
                    "unexpected_types": "",
                    "strict_correct": False,
                    "event_count": 0,
                    "processing_seconds": round(elapsed, 4),
                    "error": str(exc),
                })
                print(f"{video.name}: ERROR {exc}")

    csv_path = OUTPUT_DIR / "video_eval_details.csv"
    columns = [
        "category", "file", "status", "expected_types", "detected_types",
        "missing_types", "unexpected_types", "strict_correct",
        "event_count", "processing_seconds", "error",
    ]

    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "total_videos": total,
        "successful_videos": success,
        "processing_success_rate": success / total if total else 0,
        "strict_video_accuracy": strict_correct / total if total else 0,
        "average_processing_seconds": elapsed_total / total if total else 0,
        "normal_video_count": normal_total,
        "normal_false_alarm_count": normal_false_alarm,
        "normal_false_alarm_rate": (
            normal_false_alarm / normal_total if normal_total else None
        ),
        "risk_type_stats": {},
    }

    for risk_type, stat in type_stats.items():
        expected_num = stat["expected"]
        summary["risk_type_stats"][risk_type] = {
            **stat,
            "recall": stat["hit"] / expected_num if expected_num else None,
        }

    json_path = OUTPUT_DIR / "video_eval_summary.json"
    json_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print()
    print("=" * 72)
    print("FinAudit 视频审核评测结果")
    print("=" * 72)
    print("视频总数:", total)
    print("成功处理:", success)
    if total:
        print("处理成功率:", f"{summary['processing_success_rate'] * 100:.2f}%")
        print("严格视频准确率:", f"{summary['strict_video_accuracy'] * 100:.2f}%")
        print("平均处理耗时:", f"{summary['average_processing_seconds']:.3f}s")
    if summary["normal_false_alarm_rate"] is not None:
        print("正常视频误报率:", f"{summary['normal_false_alarm_rate'] * 100:.2f}%")

    print("各异常类型召回率:")
    for risk_type, item in summary["risk_type_stats"].items():
        recall = item["recall"]
        print(f"- {risk_type}: " + ("暂无样本" if recall is None else f"{recall * 100:.2f}%"))

    print()
    print("详细结果:", csv_path)
    print("汇总结果:", json_path)

if __name__ == "__main__":
    main()
