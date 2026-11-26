"""
SignSync - Gesture Feature Extraction & Predictor Module
Provides landmark extraction, left/right hand normalization, and real-time model inference.
"""

import os
import math
from typing import List, Tuple, Optional, Dict, Any
import numpy as np
import joblib

from paths import get_resource_path


def get_feature_names() -> List[str]:
    """
    Generate standard column names for the 131-dimensional feature vector.
    - 1 Left presence flag
    - 63 Left hand normalized landmarks (21 * 3: x, y, z)
    - 1 Right presence flag
    - 63 Right hand normalized landmarks (21 * 3: x, y, z)
    - 3 Relative wrist offsets (dx, dy, dz)
    """
    names = ["left_present"]
    for i in range(21):
        names.extend([f"lh_x_{i}", f"lh_y_{i}", f"lh_z_{i}"])

    names.append("right_present")
    for i in range(21):
        names.extend([f"rh_x_{i}", f"rh_y_{i}", f"rh_z_{i}"])

    names.extend(["wrist_dx", "wrist_dy", "wrist_dz"])
    return names


def _normalize_hand(landmarks) -> Tuple[List[float], Tuple[float, float, float], float]:
    """
    Normalizes a single hand's 21 landmarks:
    - Translation invariant: moves wrist (landmark 0) to origin (0, 0, 0).
    - Scale invariant: scales all points by max Euclidean distance from wrist.
    Returns:
        (normalized_landmarks_63, raw_wrist_point, scale)
    """
    wrist = landmarks.landmark[0]
    raw_wrist = (wrist.x, wrist.y, wrist.z)

    # 1. Wrist-relative offsets
    rel_coords = []
    max_dist = 0.0

    for lm in landmarks.landmark:
        dx = lm.x - wrist.x
        dy = lm.y - wrist.y
        dz = lm.z - wrist.z
        dist = math.sqrt(dx * dx + dy * dy + dz * dz)
        if dist > max_dist:
            max_dist = dist
        rel_coords.append((dx, dy, dz))

    if max_dist < 1e-4:
        max_dist = 1.0

    # 2. Scale normalization
    norm_features: List[float] = []
    for dx, dy, dz in rel_coords:
        norm_features.extend([dx / max_dist, dy / max_dist, dz / max_dist])

    return norm_features, raw_wrist, max_dist


def extract_landmarks(results) -> Tuple[np.ndarray, bool, int]:
    """
    Extracts a 131-element feature vector from MediaPipe Hands results.
    Consistently maps hands to 'Left' and 'Right' slots, handling missing hands
    and normalizing coordinates.

    Returns:
        (feature_vector, has_hands, hand_count)
    """
    if not results or not results.multi_hand_landmarks:
        # No hands detected: return all zeros
        return np.zeros(131, dtype=np.float32), False, 0

    hand_landmarks_list = results.multi_hand_landmarks
    handedness_list = results.multi_handedness if results.multi_handedness else []

    num_hands = len(hand_landmarks_list)
    hand_count = min(num_hands, 2)

    # Temporary storage for left and right hand data
    left_data = None
    right_data = None

    if hand_count == 1:
        lm = hand_landmarks_list[0]
        label = handedness_list[0].classification[0].label if handedness_list else "Right"
        norm_feats, raw_wrist, scale = _normalize_hand(lm)
        if label == "Left":
            left_data = (norm_feats, raw_wrist, scale)
        else:
            right_data = (norm_feats, raw_wrist, scale)

    elif hand_count >= 2:
        lm0 = hand_landmarks_list[0]
        lm1 = hand_landmarks_list[1]
        label0 = handedness_list[0].classification[0].label if len(handedness_list) > 0 else "Left"
        label1 = handedness_list[1].classification[0].label if len(handedness_list) > 1 else "Right"

        norm0, wrist0, scale0 = _normalize_hand(lm0)
        norm1, wrist1, scale1 = _normalize_hand(lm1)

        # Check for label conflict (both labeled Left or both labeled Right)
        if label0 == label1:
            # Separate by horizontal position on screen: smaller X is Left, larger X is Right
            if wrist0[0] < wrist1[0]:
                left_data = (norm0, wrist0, scale0)
                right_data = (norm1, wrist1, scale1)
            else:
                left_data = (norm1, wrist1, scale1)
                right_data = (norm0, wrist0, scale0)
        else:
            if label0 == "Left":
                left_data = (norm0, wrist0, scale0)
                right_data = (norm1, wrist1, scale1)
            else:
                left_data = (norm1, wrist1, scale1)
                right_data = (norm0, wrist0, scale0)

    # Build the 131-dimensional feature vector
    features: List[float] = []

    # Left hand slot
    if left_data is not None:
        features.append(1.0)  # left_present
        features.extend(left_data[0])  # 63 features
    else:
        features.append(0.0)  # left_present
        features.extend([0.0] * 63)

    # Right hand slot
    if right_data is not None:
        features.append(1.0)  # right_present
        features.extend(right_data[0])  # 63 features
    else:
        features.append(0.0)  # right_present
        features.extend([0.0] * 63)

    # Relative wrist offset (if both hands are present)
    if left_data is not None and right_data is not None:
        lwrist = left_data[1]
        rwrist = right_data[1]
        avg_scale = (left_data[2] + right_data[2]) / 2.0
        if avg_scale < 1e-4:
            avg_scale = 1.0
        w_dx = (rwrist[0] - lwrist[0]) / avg_scale
        w_dy = (rwrist[1] - lwrist[1]) / avg_scale
        w_dz = (rwrist[2] - lwrist[2]) / avg_scale
        features.extend([w_dx, w_dy, w_dz])
    else:
        features.extend([0.0, 0.0, 0.0])

    feature_array = np.array(features, dtype=np.float32)
    return feature_array, True, hand_count


class GesturePredictor:
    """Wrapper for loading and running the trained RandomForest gesture classifier."""

    def __init__(self, model_path: Optional[str] = None, confidence_threshold: float = 0.75):
        if model_path is None:
            self.model_path = get_resource_path("model/gesture_model.joblib")
        else:
            self.model_path = get_resource_path(model_path) if not os.path.isabs(model_path) else model_path
        self.confidence_threshold = confidence_threshold
        self.model = None
        self.classes: List[str] = []
        self.accuracy: Optional[float] = None
        self.is_loaded: bool = False
        self.load_model()

    def load_model(self) -> bool:
        """Loads the trained model from disk if present."""
        if not os.path.exists(self.model_path):
            self.is_loaded = False
            return False

        try:
            data = joblib.load(self.model_path)
            if isinstance(data, dict) and "model" in data:
                self.model = data["model"]
                self.classes = list(data.get("classes", self.model.classes_))
                self.accuracy = data.get("accuracy", None)
            else:
                self.model = data
                self.classes = list(getattr(data, "classes_", []))
            self.is_loaded = True
            return True
        except Exception as e:
            print(f"[GesturePredictor] Error loading model from {self.model_path}: {e}")
            self.is_loaded = False
            return False

    def predict(self, features: np.ndarray) -> Tuple[Optional[str], float, bool]:
        """
        Runs inference on a feature vector.
        Returns:
            (predicted_gesture, confidence_score, is_confident)
        """
        if not self.is_loaded or self.model is None:
            return None, 0.0, False

        # If no hand was present (both left and right presence = 0), skip prediction
        if features[0] == 0.0 and features[64] == 0.0:
            return None, 0.0, False

        try:
            # Reshape for single sample prediction
            x = features.reshape(1, -1)
            probabilities = self.model.predict_proba(x)[0]
            best_idx = int(np.argmax(probabilities))
            confidence = float(probabilities[best_idx])
            gesture = self.classes[best_idx]
            is_confident = confidence >= self.confidence_threshold
            return gesture, confidence, is_confident
        except Exception as e:
            print(f"[GesturePredictor] Prediction error: {e}")
            return None, 0.0, False


if __name__ == "__main__":
    print("Testing GesturePredictor...")
    names = get_feature_names()
    print(f"Feature vector length: {len(names)}")
    predictor = GesturePredictor()
    print(f"Model loaded: {predictor.is_loaded}")
    dummy_feats = np.zeros(131, dtype=np.float32)
    res = predictor.predict(dummy_feats)
    print(f"Dummy prediction on zeros: {res}")
