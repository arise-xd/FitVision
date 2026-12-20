from dataclasses import dataclass
from pathlib import Path

import numpy as np
import numpy.typing as npt

from .pose_analyzer import PoseAnalyzer
from .video_reader import VideoFrameReader, VideoMetadata


@dataclass(frozen=True, slots=True)
class VideoPoseData:
    points: npt.NDArray[np.float32] # a three‑dimensional array of the following form: [frame_number, point_number (of 33), (x,y,z,visibility)]
    timestamps_ms: npt.NDArray[np.float64]
    metadata: VideoMetadata


# takes the path to video, analyze it and returns VideoPoseData
def extract_video_points(
    video_path: str | Path,
    model_path: str | Path | None = None,
    min_detection_confidence: float = 0.6,
    min_tracking_confidence: float = 0.7,
) -> VideoPoseData:
    
    frames_points: list[npt.NDArray[np.float32]] = []
    timestamps: list[float] = []

    analyzer_kwargs = {
        "min_detection_confidence": min_detection_confidence,
        "min_tracking_confidence": min_tracking_confidence,
    }

    if model_path is not None:
        analyzer_kwargs["model_path"] = model_path

    with VideoFrameReader(video_path) as reader, PoseAnalyzer(**analyzer_kwargs) as analyzer:
        metadata = reader.video_metadata

        for frame in reader:
            keypoints = analyzer.get_points(frame)
            timestamps.append(frame.frame_timestamp_ms)

            if not keypoints:
                frame_matrix = np.zeros((33, 4), dtype=np.float32)
            else:
                frame_matrix = np.array(
                    [[kp.x, kp.y, kp.z, kp.visibility] for kp in keypoints],
                    dtype=np.float32,
                )

            frames_points.append(frame_matrix)

    if frames_points:
        points_array = np.stack(frames_points, axis=0)
    else:
        points_array = np.empty((0, 33, 4), dtype=np.float32)

    timestamps_array = np.array(timestamps, dtype=np.float64)

    return VideoPoseData(
        points=points_array,
        timestamps_ms=timestamps_array,
        metadata=metadata,
    )
