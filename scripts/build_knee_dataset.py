# usage:
# uv run /input/path... 
# uv run /input/path... --output /output/path...
#
# input_path is the path to the folder containing two subfolders: “good” and “bad,” which hold pre‑sorted videos
# output_path is the path to the folder where you want to save the dataset - it will be a table with .csv-format
# if there no --output flag then result will be saved in the input folder

import argparse
import csv
import math
import sys
from pathlib import Path
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from fitvision_ml.core.pose_analyzer import Keypoint, PoseAnalyzer
from fitvision_ml.core.video_reader import VideoFrameReader

FEATURE_COLS = [
    "max_knee_over_toe_x",
    "p90_knee_over_toe_x",
    "mean_knee_over_toe_x",
    "max_shin_angle",
    "min_knee_angle",
    "max_torso_angle",
]


def calculate_angle(p1: tuple[float, float], p2: tuple[float, float], p3: tuple[float, float]) -> float:
    u = (p1[0] - p2[0], p1[1] - p2[1])
    v = (p3[0] - p2[0], p3[1] - p2[1])
    u_len = math.hypot(*u)
    v_len = math.hypot(*v)
    if u_len * v_len == 0:
        return 180.0
    cos_val = max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (u_len * v_len)))
    return math.degrees(math.acos(cos_val))


def get_vertical_angle(top_pt: tuple[float, float], bottom_pt: tuple[float, float]) -> float:
    dx = abs(top_pt[0] - bottom_pt[0])
    dy = abs(top_pt[1] - bottom_pt[1])
    if dy == 0:
        return 90.0
    return math.degrees(math.atan2(dx, dy))


def extract_frame_features(keypoints: list[Keypoint], width: int, height: int) -> dict | None:
    pts = {kp.name: kp for kp in keypoints}

    left_vis = sum(pts[k].visibility for k in ["LEFT_HIP", "LEFT_KNEE", "LEFT_ANKLE"] if k in pts)
    right_vis = sum(pts[k].visibility for k in ["RIGHT_HIP", "RIGHT_KNEE", "RIGHT_ANKLE"] if k in pts)
    side = "LEFT" if left_vis >= right_vis else "RIGHT"

    req_keys = [
        f"{side}_SHOULDER",
        f"{side}_HIP",
        f"{side}_KNEE",
        f"{side}_ANKLE",
        f"{side}_HEEL",
        f"{side}_FOOT_INDEX",
    ]
    if not all(k in pts and pts[k].visibility >= 0.5 for k in req_keys):
        return None

    shoulder = (pts[f"{side}_SHOULDER"].x * width, pts[f"{side}_SHOULDER"].y * height)
    hip = (pts[f"{side}_HIP"].x * width, pts[f"{side}_HIP"].y * height)
    knee = (pts[f"{side}_KNEE"].x * width, pts[f"{side}_KNEE"].y * height)
    ankle = (pts[f"{side}_ANKLE"].x * width, pts[f"{side}_ANKLE"].y * height)
    heel = (pts[f"{side}_HEEL"].x * width, pts[f"{side}_HEEL"].y * height)
    toe = (pts[f"{side}_FOOT_INDEX"].x * width, pts[f"{side}_FOOT_INDEX"].y * height)

    direction = 1.0 if toe[0] > heel[0] else -1.0
    shin_length = math.hypot(knee[0] - ankle[0], knee[1] - ankle[1])
    if shin_length == 0:
        return None

    return {
        "side": side,
        "norm_knee_over_toe_x": ((knee[0] - toe[0]) * direction) / shin_length,
        "shin_angle": get_vertical_angle(knee, ankle),
        "knee_angle": calculate_angle(hip, knee, ankle),
        "torso_angle": get_vertical_angle(shoulder, hip),
    }


def process_video(video_path: Path, label: int | None = None) -> dict | None:
    knee_x_list = []
    shin_angle_list = []
    knee_angle_list = []
    torso_angle_list = []
    sides = []

    with VideoFrameReader(video_path) as reader, PoseAnalyzer() as analyzer:
        w, h = reader.video_metadata.width, reader.video_metadata.height
        for frame in reader:
            keypoints = analyzer.get_points(frame)
            if not keypoints:
                continue

            feats = extract_frame_features(keypoints, w, h)
            if feats is None:
                continue

            if feats["knee_angle"] < 160.0:
                knee_x_list.append(feats["norm_knee_over_toe_x"])
                shin_angle_list.append(feats["shin_angle"])
                knee_angle_list.append(feats["knee_angle"])
                torso_angle_list.append(feats["torso_angle"])
                sides.append(feats["side"])

    if not knee_x_list:
        return None

    dominant_side = max(set(sides), key=sides.count)

    result = {
        "video_name": video_path.name,
        "active_frames": len(knee_x_list),
        "side": dominant_side,
        "max_knee_over_toe_x": round(float(np.max(knee_x_list)), 4),
        "p90_knee_over_toe_x": round(float(np.percentile(knee_x_list, 90)), 4),
        "mean_knee_over_toe_x": round(float(np.mean(knee_x_list)), 4),
        "max_shin_angle": round(float(np.max(shin_angle_list)), 2),
        "min_knee_angle": round(float(np.min(knee_angle_list)), 2),
        "max_torso_angle": round(float(np.max(torso_angle_list)), 2),
    }
    if label is not None:
        result["label"] = label

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Сбор агрегированного датасета из папки, содержащей подпапки good/ и bad/."
    )
    parser.add_argument(
        "dataset_dir",
        type=Path,
        help="Путь к папке с подпапками good и bad (например: /home/matki/snap/ProjectPAC/dataset/knee_gone)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Путь для сохранения CSV (по умолчанию сохранит в <dataset_dir>/dataset.csv)",
    )
    args = parser.parse_args()

    base_dir = args.dataset_dir
    if not base_dir.is_dir():
        print(f"[Ошибка] Указанная папка не существует: {base_dir}")
        return

    output_csv = args.output if args.output is not None else base_dir / "dataset.csv"

    folders = {
        base_dir / "good": 0,
        base_dir / "bad": 1,
    }

    rows = []
    for folder, label in folders.items():
        if not folder.exists():
            print(f"[Пропуск] Подпапка не найдена: {folder}")
            continue

        videos = sorted([p for p in folder.iterdir() if p.suffix.lower() in {".mp4", ".mov", ".avi", ".mkv"}])
        print(f"Обработка папки '{folder.name}' (класс {label}): найдено {len(videos)} видео...")

        for video_path in videos:
            row = process_video(video_path, label)
            if row:
                rows.append(row)
                print(
                    f"  [OK] {video_path.name} -> активных кадров: {row['active_frames']}, "
                    f"p90 вынос X: {row['p90_knee_over_toe_x']}, max голень: {row['max_shin_angle']}°"
                )
            else:
                print(f"  [Ошибка] Не найдены активные кадры приседа: {video_path.name}")

    if not rows:
        print("Нет данных для сохранения. Проверь, что видео лежат в подпапках good/ и bad/.")
        return

    fieldnames = ["video_name", "active_frames", "side", *FEATURE_COLS, "label"]

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nГотово! Сохранено {len(rows)} строк в файл: {output_csv}")



if __name__ == "__main__":
    main()