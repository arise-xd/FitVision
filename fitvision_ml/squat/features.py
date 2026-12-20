import numpy as np
import numpy.typing as npt

TARGET_STEPS = 30

SQUAT_LANDMARKS = {
    "LEFT_SHOULDER": 11,
    "RIGHT_SHOULDER": 12,
    "LEFT_HIP": 23,
    "RIGHT_HIP": 24,
    "LEFT_KNEE": 25,
    "RIGHT_KNEE": 26,
    "LEFT_ANKLE": 27,
    "RIGHT_ANKLE": 28,
    "LEFT_HEEL": 29,
    "RIGHT_HEEL": 30,
    "LEFT_FOOT_INDEX": 31,
    "RIGHT_FOOT_INDEX": 32,
}


def calculate_angle_vec(p1: np.ndarray, p2: np.ndarray, p3: np.ndarray) -> float:
    u = p1 - p2
    v = p3 - p2
    norm = np.linalg.norm(u) * np.linalg.norm(v)
    if norm == 0:
        return 180.0
    cos_val = np.clip(np.dot(u, v) / norm, -1.0, 1.0)
    return float(np.degrees(np.arccos(cos_val)))


def get_vertical_angle_vec(top_pt: np.ndarray, bottom_pt: np.ndarray) -> float:
    dx = abs(float(top_pt[0] - bottom_pt[0]))
    dy = abs(float(top_pt[1] - bottom_pt[1]))
    if dy == 0:
        return 90.0
    return float(np.degrees(np.arctan2(dx, dy)))


def resample_series(series: np.ndarray, target_len: int = TARGET_STEPS) -> np.ndarray:
    orig_len = len(series)
    if orig_len == target_len:
        return series
    orig_x = np.linspace(0.0, 1.0, orig_len)
    target_x = np.linspace(0.0, 1.0, target_len)
    return np.interp(target_x, orig_x, series)


def extract_squat_features(points: npt.NDArray[np.float32], w: int, h: int) -> dict[str, float] | None:

    if len(points) == 0:
        return None

    valid_mask = (points[:, 23, 3] >= 0.5) | (points[:, 24, 3] >= 0.5)
    valid_points = points[valid_mask]

    if len(valid_points) < 5:
        return None

    rep_px = valid_points[:, :, :2].copy()
    rep_px[:, :, 0] *= w
    rep_px[:, :, 1] *= h
    num_frames = len(rep_px)

    left_knee_angles = np.zeros(num_frames)
    right_knee_angles = np.zeros(num_frames)
    left_shin_angles = np.zeros(num_frames)
    right_shin_angles = np.zeros(num_frames)
    torso_angles = np.zeros(num_frames)
    left_knee_over_toe = np.zeros(num_frames)
    right_knee_over_toe = np.zeros(num_frames)
    knee_to_ankle_width_ratio = np.zeros(num_frames)
    hip_tilt = np.zeros(num_frames)
    shoulder_tilt = np.zeros(num_frames)

    norm_coords = {name: np.zeros((num_frames, 2)) for name in SQUAT_LANDMARKS}

    for i in range(num_frames):
        p = rep_px[i]
        pelvis_center = (p[23] + p[24]) / 2.0
        shoulder_center = (p[11] + p[12]) / 2.0

        torso_len = float(np.linalg.norm(shoulder_center - pelvis_center))
        if torso_len == 0:
            torso_len = 1.0

        for name, idx in SQUAT_LANDMARKS.items():
            norm_coords[name][i] = (p[idx] - pelvis_center) / torso_len

        left_knee_angles[i] = calculate_angle_vec(p[23], p[25], p[27])
        right_knee_angles[i] = calculate_angle_vec(p[24], p[26], p[28])

        left_shin_angles[i] = get_vertical_angle_vec(p[25], p[27])
        right_shin_angles[i] = get_vertical_angle_vec(p[26], p[28])
        torso_angles[i] = get_vertical_angle_vec(shoulder_center, pelvis_center)

        dir_left = 1.0 if p[31, 0] > p[29, 0] else -1.0
        shin_len_l = max(float(np.linalg.norm(p[25] - p[27])), 1.0)
        left_knee_over_toe[i] = ((p[25, 0] - p[31, 0]) * dir_left) / shin_len_l

        dir_right = 1.0 if p[32, 0] > p[30, 0] else -1.0
        shin_len_r = max(float(np.linalg.norm(p[26] - p[28])), 1.0)
        right_knee_over_toe[i] = ((p[26, 0] - p[32, 0]) * dir_right) / shin_len_r

        ankle_width = max(abs(float(p[27, 0] - p[28, 0])), 1.0)
        knee_width = abs(float(p[25, 0] - p[26, 0]))
        knee_to_ankle_width_ratio[i] = knee_width / ankle_width

        hip_tilt[i] = abs(float(p[23, 1] - p[24, 1])) / torso_len
        shoulder_tilt[i] = abs(float(p[11, 1] - p[12, 1])) / torso_len

    features: dict[str, float] = {}

    metrics_series = {
        "l_knee_ang": left_knee_angles,
        "r_knee_ang": right_knee_angles,
        "l_shin_ang": left_shin_angles,
        "r_shin_ang": right_shin_angles,
        "torso_ang": torso_angles,
        "l_knee_toe_x": left_knee_over_toe,
        "r_knee_toe_x": right_knee_over_toe,
        "knee_ankle_ratio": knee_to_ankle_width_ratio,
        "hip_tilt": hip_tilt,
        "shoulder_tilt": shoulder_tilt,
    }

    for metric_name, series in metrics_series.items():
        resampled = resample_series(series, TARGET_STEPS)
        for step in range(TARGET_STEPS):
            features[f"{metric_name}_t{step:02d}"] = round(float(resampled[step]), 4)

    for pt_name, xy_series in norm_coords.items():
        res_x = resample_series(xy_series[:, 0], TARGET_STEPS)
        res_y = resample_series(xy_series[:, 1], TARGET_STEPS)
        for step in range(TARGET_STEPS):
            features[f"{pt_name}_x_t{step:02d}"] = round(float(res_x[step]), 4)
            features[f"{pt_name}_y_t{step:02d}"] = round(float(res_y[step]), 4)

    return features
