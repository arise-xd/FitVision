from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import numpy.typing as npt
import pandas as pd

from .features import extract_squat_features

DEFAULT_MODELS_DIR = Path(__file__).resolve().parents[2] / "models"

@dataclass(frozen=True, slots=True)
class ErrorPrediction:
    error_name: str
    has_error: bool
    confidence: float

def load_squat_model(error_name: str, models_dir: Path = DEFAULT_MODELS_DIR) -> Any:
    clean_name = error_name.removesuffix(".joblib")
    model_path = models_dir / f"{clean_name}.joblib"
    if not model_path.is_file():
        raise FileNotFoundError(f"Модель не найдена: {model_path}")
    return joblib.load(model_path)

def predict_repetition_error(
    rep_points: npt.NDArray[np.float32],
    width: int,
    height: int,
    error_name: str,
    model: Any | None = None,
) -> ErrorPrediction | None:
    features = extract_squat_features(rep_points, width, height)
    if features is None:
        return None

    loaded_model = model if model is not None else load_squat_model(error_name)

    expected_cols = list(loaded_model.feature_names_in_)
    X_new = pd.DataFrame([features])[expected_cols]

    pred_class = int(loaded_model.predict(X_new)[0])
    probs = loaded_model.predict_proba(X_new)[0]

    return ErrorPrediction(
        error_name=error_name,
        has_error=bool(pred_class == 1),
        confidence=float(probs[pred_class]),
    )
