# usage:
# uv run scripts/test_depth_error.py /path/to/video

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from fitvision_ml.core.get_points_data import extract_video_points
from fitvision_ml.squat.predictor import predict_repetition_error


def main():
    parser = argparse.ArgumentParser(description="Тест модели insufficient_depth на видео одного повторения.")
    parser.add_argument("video_path", type=Path, help="Путь к видеофайлу")
    args = parser.parse_args()

    if not args.video_path.is_file():
        print(f"[Ошибка] Видео не найдено: {args.video_path}")
        sys.exit(1)

    print(f"Анализ видео '{args.video_path.name}'...")
    pose_data = extract_video_points(args.video_path)

    result = predict_repetition_error(
        rep_points=pose_data.points,
        width=pose_data.metadata.width,
        height=pose_data.metadata.height,
        error_name="insufficient_depth",
    )

    if result is None:
        print("[Ошибка] Не удалось распознать скелет человека на видео.")
        sys.exit(1)

    print("\n" + "=" * 45)
    if result.has_error:
        print("РЕЗУЛЬТАТ: ❌ Обнаружена недостаточная глубина приседа")
    else:
        print("РЕЗУЛЬТАТ: ✅ Глубина в норме")
    print(f"Уверенность модели: {result.confidence:.1%}")
    print("=" * 45)


if __name__ == "__main__":
    main()
