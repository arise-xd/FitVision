# usage:
# uv run scripts/train_model_squat.py error_name /path/to/dataset.csv

import argparse
import sys
from pathlib import Path

import joblib
import pandas as pd
from pandas.errors import EmptyDataError, ParserError
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"

META_COLS = {"video_name", "frames_count", "label"}


def main():
    parser = argparse.ArgumentParser(
        description="Обучение модели приседаний на всех признаках из CSV-датасета."
    )
    parser.add_argument(
        "model_name",
        type=str,
        help="Имя выходного файла модели без расширения (например: squat_knee_over_toe)",
    )
    parser.add_argument(
        "dataset_path",
        type=Path,
        help="Путь к CSV-файлу с датасетом",
    )
    args = parser.parse_args()

    if not args.dataset_path.is_file():
        print(f"[Ошибка] Файл датасета не найден: {args.dataset_path}")
        sys.exit(1)

    try:
        df = pd.read_csv(args.dataset_path)
    except (EmptyDataError, ParserError, UnicodeDecodeError) as e:
        print(f"[Ошибка] Некорректный или пустой CSV-файл ({e})")
        sys.exit(1)

    if "label" not in df.columns:
        print("[Ошибка] В датасете отсутствует обязательная колонка 'label'.")
        sys.exit(1)

    feature_cols = [col for col in df.columns if col not in META_COLS]
    if not feature_cols:
        print("[Ошибка] В датасете не найдены колонки с признаками.")
        sys.exit(1)

    df = df.dropna(subset=feature_cols + ["label"])
    df = df.drop_duplicates(subset=feature_cols)

    class_counts = df["label"].value_counts()
    if len(class_counts) < 2 or int(class_counts.min()) < 2:
        print("[Ошибка] Недостаточно примеров обоих классов (нужно минимум по 2 на класс).")
        sys.exit(1)

    n_splits = min(5, int(class_counts.min()))

    print(f"Признаков передано в модель: {len(feature_cols)}")
    print(f"Уникальных примеров: {len(df)} (класс 0: {class_counts.get(0, 0)}, класс 1: {class_counts.get(1, 0)})")

    X = df[feature_cols]
    y = df["label"]

    models = {
        "LogisticRegression_L1": make_pipeline(
            StandardScaler(),
            LogisticRegression(l1_ratio=1.0, solver="liblinear", C=1.0, random_state=42),
        ),
        "RandomForest": RandomForestClassifier(
            n_estimators=200, max_depth=4, max_features="sqrt", random_state=42
        ),
    }

    cv = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

    best_model_name = None
    best_score = -1.0

    print(f"\nОценка качества ({n_splits}-fold Cross-Validation):")
    for name, model in models.items():
        scores = cross_val_score(model, X, y, cv=cv, scoring="accuracy")
        mean_acc = scores.mean()
        print(f"  {name}: Accuracy = {mean_acc:.2%} (по фолдам: {[round(s, 2) for s in scores]})")
        if mean_acc > best_score:
            best_score = mean_acc
            best_model_name = name

    final_model = models[best_model_name]
    final_model.fit(X, y)

    output_path = MODELS_DIR / f"{args.model_name}.joblib"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(final_model, output_path)
    print(f"\nЛучшая модель ({best_model_name}) обучена на всех признаках и сохранена в: {output_path}")


if __name__ == "__main__":
    main()
