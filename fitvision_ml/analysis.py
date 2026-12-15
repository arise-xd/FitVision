from pathlib import Path

from fitvision_ml.squat.side.repetitions import (
    detect_repetitions,
    knee_angle_video,
)


def analyze_video(video_path: str | Path, side):
    angles = knee_angle_video(video_path, side)
    repetitions = detect_repetitions(angles)
    result = dict()
    result["repetitionCount"] = len(repetitions)
    result["repetitions"] = []

    for repetition in repetitions:
        result["repetitions"].append(
            {
                "startMs": repetition["start"]["timestamp_ms"],
                "bottomMs": repetition["bottom"]["timestamp_ms"],
                "endMs": repetition["end"]["timestamp_ms"],
            }
        )

    return result
