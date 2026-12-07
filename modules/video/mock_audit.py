def mock_video_audit(file_name: str):
    demo_map = {
        "见证视频-多人出境.mp4": [{
            "type": "multiple_faces",
            "start_time": 5.2,
            "end_time": 8.7,
            "confidence": 0.96,
            "risk_level": "high"
        }],
        "见证视频-闭眼.mp4": [{
            "type": "eyes_closed",
            "start_time": 3.1,
            "end_time": 4.2,
            "confidence": 0.91,
            "risk_level": "medium"
        }],
        "见证视频-客户离开.mp4": [{
            "type": "customer_leave",
            "start_time": 7.5,
            "end_time": 11.4,
            "confidence": 0.94,
            "risk_level": "high"
        }],
        "见证视频-画面模糊.mp4": [{
            "type": "blur",
            "start_time": 0.0,
            "end_time": 6.0,
            "confidence": 0.88,
            "risk_level": "medium"
        }]
    }
    events = demo_map.get(file_name, [])
    return {
        "file_name": file_name,
        "mode": "mock",
        "result": "manual_review" if events else "pass",
        "events": events
    }
