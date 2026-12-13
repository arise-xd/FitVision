# usage:
# uv run scripts/predict_knee_error.py /path/to/video.mp4 model_name

import argparse
import sys
from pathlib import Path
import joblib
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from scripts.build_knee_dataset import FEATURE_COLS, process_video

MODELS_DIR = PROJECT_ROOT / "models"


def main():
    parser = argparse.ArgumentParser(
        description="Проверка нового видео на выход коленей за носки по всему повторению."
    )
    parser.add_argument("video_path", type=Path, help="Путь к тестовому видеофайлу")
    parser.add_argument(
        "model_name",
        type=str,
        nargs="?",
        default="side_knee_error_model",
        help="Имя файла модели в папке models/ (по умолчанию: side_knee_error_model)",
    )
    args = parser.parse_args()


    clean_model_name = args.model_name.removesuffix(".joblib")
    model_path = MODELS_DIR / f"{clean_model_name}.joblib"

    if not model_path.is_file():
        print(f"[Ошибка] Файл модели не найден по пути: {model_path}")
        return

    if not args.video_path.is_file():
        print(f"[Ошибка] Видеофайл не найден по пути: {args.video_path}")
        return

    model = joblib.load(model_path)

    print(f"Модель: {model_path.name}")
    print(f"Анализируем видео: {args.video_path.name}...")
    data = process_video(args.video_path)

    if data is None:
        print("Не удалось распознать скелет или активную фазу приседа на этом видео.")
        return

    X_new = pd.DataFrame([data])[FEATURE_COLS]

    prediction = model.predict(X_new)[0]
    probabilities = model.predict_proba(X_new)[0]

    print("\n" + "=" * 50)
    print(f"Активных кадров приседа: {data['active_frames']} (сторона: {data['side']})")
    print(f"Замеры: p90 вынос X = {data['p90_knee_over_toe_x']}, max вынос X = {data['max_knee_over_toe_x']}")
    print(f"        max угол голени = {data['max_shin_angle']}°, min угол колена = {data['min_knee_angle']}°")
    print("-" * 50)

    if prediction == 1:
        print("ВЕРДИКТ: ❌ ЕСТЬ ОШИБКА (выход коленей за носки)")
        print(f"Уверенность модели: {probabilities[1]:.1%}")
    else:
        print("ВЕРДИКТ: ✅ ТЕХНИКА В НОРМЕ")
        print(f"Уверенность модели: {probabilities[0]:.1%}")
    print("=" * 50)


if __name__ == "__main__":
    main()
