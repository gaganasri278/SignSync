"""
SignSync - Camera & MediaPipe Background Worker
Handles camera capture, MediaPipe 2-hand tracking, and real-time inference in a dedicated QThread.
Keeps the PySide6 UI thread running at a smooth 60 FPS without camera latency.
"""

import time
import threading
from typing import Optional
import cv2
import mediapipe as mp
import numpy as np
from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage

from predictor import GesturePredictor, extract_landmarks


class CameraWorker(QThread):
    """Worker thread for asynchronous webcam capture and MediaPipe processing."""

    frame_ready = Signal(QImage)
    detection_ready = Signal(object, float, int)  # (gesture_name, confidence, hand_count)
    fps_updated = Signal(float)
    camera_error = Signal(str)
    camera_ready = Signal(int)
    camera_state_changed = Signal(bool)  # True = Active, False = Off/Released

    def __init__(self, camera_id: int = 0, confidence_threshold: float = 0.75, parent=None):
        super().__init__(parent)
        self.camera_id = camera_id
        self.confidence_threshold = confidence_threshold
        self.is_running = True
        self.is_paused = False
        self.camera_enabled = True

        self._cam_lock = threading.Lock()
        self._pending_camera_id: Optional[int] = None
        self._pending_camera_enabled: Optional[bool] = None

        # ML Predictor
        self.predictor = GesturePredictor(confidence_threshold=confidence_threshold)

        # MediaPipe Hands
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.mp_draw_styles = mp.solutions.drawing_styles

    def set_camera(self, camera_id: int):
        """Thread-safe request to switch camera device."""
        with self._cam_lock:
            self._pending_camera_id = camera_id

    def set_camera_enabled(self, enabled: bool):
        """Thread-safe request to turn camera capture ON or OFF."""
        with self._cam_lock:
            self._pending_camera_enabled = enabled

    def set_confidence_threshold(self, threshold: float):
        self.confidence_threshold = threshold
        self.predictor.confidence_threshold = threshold

    def stop(self):
        self.is_running = False
        self.wait(1500)

    def run(self):
        hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))

        cap = None
        current_cam = self.camera_id

        def open_cap(cam_id: int) -> bool:
            nonlocal cap, current_cam
            if cap is not None:
                cap.release()
                cap = None

            new_cap = cv2.VideoCapture(cam_id)
            if not new_cap.isOpened():
                new_cap.release()
                self.camera_error.emit(f"Could not open camera {cam_id}. Please check device connection.")
                return False

            new_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            new_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            cap = new_cap
            current_cam = cam_id
            self.camera_id = cam_id
            self.camera_ready.emit(cam_id)
            return True

        # Open initial camera if enabled
        if self.camera_enabled:
            open_cap(current_cam)

        prev_time = time.time()
        fps_counter = 0
        fps_timer = prev_time

        try:
            while self.is_running:
                # Check for camera ON/OFF toggle or device switch request
                requested_state = None
                requested_cam = None
                with self._cam_lock:
                    if self._pending_camera_enabled is not None:
                        requested_state = self._pending_camera_enabled
                        self._pending_camera_enabled = None
                    if self._pending_camera_id is not None:
                        requested_cam = self._pending_camera_id
                        self._pending_camera_id = None

                # Handle camera state toggle
                if requested_state is not None:
                    if not requested_state:
                        # Turn OFF camera: release cv2.VideoCapture hardware
                        self.camera_enabled = False
                        if cap is not None:
                            cap.release()
                            cap = None
                        self.camera_state_changed.emit(False)
                    else:
                        # Turn ON camera: reopen cv2.VideoCapture
                        self.camera_enabled = True
                        success = open_cap(current_cam)
                        self.camera_state_changed.emit(success)

                # Handle camera device switch
                if requested_cam is not None:
                    current_cam = requested_cam
                    if self.camera_enabled:
                        open_cap(requested_cam)

                if not self.camera_enabled or self.is_paused or cap is None or not cap.isOpened():
                    time.sleep(0.05)
                    continue

                success, frame = cap.read()
                if not success:
                    self.camera_error.emit(f"Failed to read frame from camera {current_cam}.")
                    time.sleep(0.1)
                    continue

                # Mirror camera horizontally for natural interaction
                frame = cv2.flip(frame, 1)

                # Conservative photometric enhancement on a separate detection frame (LAB-CLAHE)
                # Preserves original 'frame' for natural preview; lifts shadowed hands under backlighting
                lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                enhanced_l = clahe.apply(l)
                enhanced_lab = cv2.merge([enhanced_l, a, b])
                detection_rgb = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2RGB)

                # Process with MediaPipe using the enhanced detection frame
                results = hands.process(detection_rgb)

                # Draw landmarks on frame
                if results.multi_hand_landmarks:
                    for hand_landmarks in results.multi_hand_landmarks:
                        self.mp_draw.draw_landmarks(
                            frame,
                            hand_landmarks,
                            self.mp_hands.HAND_CONNECTIONS,
                            self.mp_draw_styles.get_default_hand_landmarks_style(),
                            self.mp_draw_styles.get_default_hand_connections_style()
                        )

                # Extract features & predict
                features, has_hands, hand_count = extract_landmarks(results)

                predicted_gesture = None
                confidence = 0.0

                if self.predictor.is_loaded and has_hands:
                    pred_g, conf, _ = self.predictor.predict(features)
                    predicted_gesture = pred_g
                    confidence = conf

                # Emit detection data
                self.detection_ready.emit(predicted_gesture, confidence, hand_count)

                # Convert OpenCV BGR frame to QImage
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_frame.shape
                bytes_per_line = ch * w
                q_img = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
                self.frame_ready.emit(q_img.copy())

                # Calculate FPS
                fps_counter += 1
                curr_time = time.time()
                if curr_time - fps_timer >= 1.0:
                    fps = fps_counter / (curr_time - fps_timer)
                    self.fps_updated.emit(fps)
                    fps_counter = 0
                    fps_timer = curr_time

                # Cap at ~30 FPS to reduce CPU consumption
                elapsed = time.time() - curr_time
                if elapsed < 0.03:
                    time.sleep(0.03 - elapsed)

        finally:
            if cap is not None:
                cap.release()
            hands.close()
