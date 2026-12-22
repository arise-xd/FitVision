# usage:
# uv run scripts/build_dataset.py erroe_name /path/to/folder_with_2_folders

import argparse
import csv
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from fitvision_ml.core.get_points_data import extract_video_points
from fitvision_ml.squat.features import extract_squat_features


def main():
    parser = argparse.ArgumentParser(description="Сбор датасета приседаний из папок yes/ и no/.")
    parser.add_argument("error_name", type=str, help="Название ошибки (например: knee_over_toe)")
    parser.add_argument("dataset_dir", type=Path, help="Путь к папке с подпапками yes/ и no/")
    parser.add_argument("--output", type=Path, default=None, help="Путь сохранения CSV")
    args = parser.parse_args()

    base_dir = args.dataset_dir
    yes_dir, no_dir = base_dir / "yes", base_dir / "no"
    if not yes_dir.is_dir() or not no_dir.is_dir():
        print(f"[Ошибка] В папке {base_dir} должны быть подпапки 'yes' и 'no'.")
        sys.exit(1)

    if args.output is None:
        output_csv = base_dir / f"{args.error_name}_dataset.csv"
    elif args.output.suffix.lower() == ".csv":
        output_csv = args.output
    else:
        output_csv = args.output / f"{args.error_name}_dataset.csv"

    rows = []
    video_exts = {".mp4", ".mov", ".avi", ".mkv"}

    for folder, label in [(no_dir, 0), (yes_dir, 1)]:
        videos = sorted([p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in video_exts])
        print(f"Обработка '{folder.name}' (label={label}): найдено {len(videos)} видео...")

        for video_path in videos:
            pose_data = extract_video_points(video_path)
            features = extract_squat_features(pose_data.points, pose_data.metadata.width, pose_data.metadata.height)

            if features is not None:
                row = {"video_name": video_path.name, **features, "label": label}
                rows.append(row)
                print(f"  [OK] {video_path.name}")
            else:
                print(f"  [Пропуск] Не удалось распознать скелет: {video_path.name}")

    if not rows:
        print("[Ошибка] Нет данных для сохранения.")
        sys.exit(1)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nГотово! Сохранено {len(rows)} строк в: {output_csv}")


if __name__ == "__main__":
    main()
