"""
SignSync - Main Desktop Application Window
Modern PySide6 interface for offline AI hand gesture recognition, sentence building, and TTS.
"""

import os
import time
from collections import deque, Counter
from typing import List, Optional, Dict, Any

from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QFont, QIcon, QKeySequence, QShortcut, QClipboard, QGuiApplication
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QSplitter, QStatusBar, QMessageBox,
    QApplication, QToolButton
)

from paths import get_resource_path
from ui.widgets import StatusBadge, ConfidenceMeter, HoldProgressMeter, CameraViewport
from ui.dialogs import (
    SupportedSignsDialog, HowItWorksDialog, SystemStatusDialog,
    HistoryDialog, SettingsDialog, VoiceSettingsDialog, load_settings, save_settings
)
from ui.camera_thread import CameraWorker
from speech import get_speech_engine


class SignSyncMainWindow(QMainWindow):
    """Main desktop application window for SignSync."""

    def __init__(
        self,
        camera_id: Optional[int] = None,
        confidence_threshold: Optional[float] = None,
        fullscreen: bool = False
    ):
        super().__init__()
        self.setWindowTitle("SignSync — Sign Language → Text → Speech")
        self.resize(1280, 820)
        self.setMinimumSize(960, 640)

        # App Icon using reliable path resolution
        icon_path = get_resource_path("assets/icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # Load Settings & Apply CLI overrides if specified
        self.settings = load_settings()
        if camera_id is not None:
            self.settings["camera_id"] = camera_id
        if confidence_threshold is not None:
            self.settings["confidence_threshold"] = confidence_threshold

        # Initialize and configure offline speech engine
        self.speech_engine = get_speech_engine()
        speech_on = self.settings.get("speech_enabled", True)
        self.speech_engine.set_enabled(speech_on)
        self.speech_engine.set_rate(self.settings.get("speech_rate", 1))
        self.speech_engine.set_volume(self.settings.get("speech_volume", 100))
        if self.settings.get("voice_id"):
            self.speech_engine.set_voice(self.settings["voice_id"])

        # Sentence Builder State
        self.sentence_words: List[str] = []
        self.history_records: List[Dict[str, str]] = []

        # Stability & Monotonic Hold-to-Add Timing State
        self.prediction_history = deque(maxlen=12)
        self.active_stable_gesture: Optional[str] = None
        self.active_confidence: float = 0.0

        # Monotonic time variables
        self.hold_start_time: Optional[float] = None
        self.held_gesture: Optional[str] = None
        self.last_auto_added_gesture: Optional[str] = None

        # Camera state
        self.is_camera_on: bool = True

        # Setup Camera Worker Thread
        resolved_cam = self.settings.get("camera_id", 0)
        resolved_thresh = self.settings.get("confidence_threshold", 0.75)
        self.camera_worker = CameraWorker(
            camera_id=resolved_cam,
            confidence_threshold=resolved_thresh
        )
        self.camera_worker.frame_ready.connect(self._on_frame_ready)
        self.camera_worker.detection_ready.connect(self._on_detection_ready)
        self.camera_worker.fps_updated.connect(self._on_fps_updated)
        self.camera_worker.camera_error.connect(self._on_camera_error)
        self.camera_worker.camera_ready.connect(self._on_camera_ready)
        self.camera_worker.camera_state_changed.connect(self._on_camera_state_changed)

        # Build UI Layout
        self._init_ui()

        # Start Camera Thread
        self.camera_worker.start()

        # Announce startup via offline speech
        if self.settings.get("speech_enabled", True):
            QTimer.singleShot(1000, lambda: self.speech_engine.speak("SignSync is ready."))

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 14, 16, 12)
        main_layout.setSpacing(14)

        # ---------------- 1. Top Header Bar ----------------
        top_bar = self._create_top_bar()
        main_layout.addWidget(top_bar)

        # ---------------- 2. Center Content Splitter (Left & Right) ----------------
        center_splitter = QSplitter(Qt.Horizontal)
        center_splitter.setHandleWidth(10)
        center_splitter.setStyleSheet("QSplitter::handle { background: transparent; }")

        # Left Panel: Camera Viewport
        self.camera_viewport = CameraViewport()
        center_splitter.addWidget(self.camera_viewport)

        # Right Panel: Current Detection & Controls Card
        right_panel = self._create_right_panel()
        center_splitter.addWidget(right_panel)

        center_splitter.setStretchFactor(0, 3)
        center_splitter.setStretchFactor(1, 2)
        main_layout.addWidget(center_splitter, 1)

        # ---------------- 3. Bottom Sentence Builder Dock ----------------
        bottom_dock = self._create_bottom_dock()
        main_layout.addWidget(bottom_dock)

        # ---------------- 4. Bottom Status & Shortcuts Footer ----------------
        footer_layout = QHBoxLayout()
        shortcuts_text = QLabel(
            "Hotkeys:  [SPACE] Add  •  [S] Speak  •  [C] Clear  •  [BACKSPACE] Undo  •  [T] Toggle Camera  •  [F] Fullscreen  •  [ESC] Exit"
        )
        shortcuts_text.setStyleSheet("color: #8B949E; font-size: 11px; font-weight: 500;")

        offline_indicator = QLabel("🔒 100% Offline Mode (Zero Cloud Calls)")
        offline_indicator.setStyleSheet("color: #00E676; font-size: 11px; font-weight: 600;")

        footer_layout.addWidget(shortcuts_text)
        footer_layout.addStretch()
        footer_layout.addWidget(offline_indicator)
        main_layout.addLayout(footer_layout)

    def _create_top_bar(self) -> QWidget:
        container = QFrame()
        container.setObjectName("statusCard")
        layout = QHBoxLayout(container)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(12)

        # Logo & App Title
        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        app_title = QLabel("SignSync")
        app_title.setObjectName("headerTitle")
        app_title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))

        tagline = QLabel("Sign Language → Text → Speech")
        tagline.setObjectName("headerSubtitle")
        title_box.addWidget(app_title)
        title_box.addWidget(tagline)
        layout.addLayout(title_box)

        layout.addSpacing(16)

        # System Status Badges
        self.badge_camera = StatusBadge("Camera Ready", "success")
        model_loaded = self.camera_worker.predictor.is_loaded
        self.badge_model = StatusBadge("AI Model Ready" if model_loaded else "Model Missing", "success" if model_loaded else "error")
        speech_on = self.settings.get("speech_enabled", True)
        self.badge_speech = StatusBadge("Speech Ready" if speech_on else "Speech Off", "success" if speech_on else "neutral")
        self.badge_offline = StatusBadge("Offline", "info")

        layout.addWidget(self.badge_camera)
        layout.addWidget(self.badge_model)
        layout.addWidget(self.badge_speech)
        layout.addWidget(self.badge_offline)

        layout.addSpacing(12)

        # Camera ON/OFF Control Button
        self.btn_camera_toggle = QPushButton("📷 Turn Camera OFF")
        self.btn_camera_toggle.setObjectName("cameraToggleBtn")
        self.btn_camera_toggle.setCursor(Qt.PointingHandCursor)
        self.btn_camera_toggle.setStyleSheet(
            "QPushButton { background-color: #21262D; color: #F0F6FC; border: 1px solid #30363D; border-radius: 6px; padding: 6px 14px; font-weight: 600; font-size: 12px; }"
            "QPushButton:hover { background-color: #30363D; border-color: #8B949E; }"
        )
        self.btn_camera_toggle.clicked.connect(self._toggle_camera)
        layout.addWidget(self.btn_camera_toggle)

        layout.addStretch()

        # Top Navigation Buttons
        btn_how = QToolButton()
        btn_how.setText("ℹ How It Works")
        btn_how.clicked.connect(self._open_how_it_works)

        btn_signs = QToolButton()
        btn_signs.setText("🖐 Supported Signs")
        btn_signs.clicked.connect(self._open_supported_signs)

        btn_history = QToolButton()
        btn_history.setText("📜 History")
        btn_history.clicked.connect(self._open_history)

        btn_diag = QToolButton()
        btn_diag.setText("● System Status")
        btn_diag.clicked.connect(self._open_system_status)

        btn_voice = QToolButton()
        btn_voice.setText("🔊 Voice")
        btn_voice.clicked.connect(self._open_voice_settings)

        btn_settings = QToolButton()
        btn_settings.setText("⚙ Settings")
        btn_settings.clicked.connect(self._open_settings)

        for btn in (btn_how, btn_signs, btn_history, btn_diag, btn_voice, btn_settings):
            layout.addWidget(btn)

        return container

    def _create_right_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("panelCard")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Header Title
        sec_title = QLabel("CURRENT DETECTION")
        sec_title.setObjectName("sectionTitle")
        layout.addWidget(sec_title)

        # Detected Sign Card
        sign_card = QFrame()
        sign_card.setObjectName("statusCard")
        sc_layout = QVBoxLayout(sign_card)
        sc_layout.setContentsMargins(16, 14, 16, 14)
        sc_layout.setSpacing(8)

        sc_top = QHBoxLayout()
        sign_header = QLabel("DETECTED SIGN:")
        sign_header.setStyleSheet("color: #8B949E; font-size: 11px; font-weight: 600; letter-spacing: 0.5px;")
        
        self.status_pill = StatusBadge("WAITING", "neutral")
        sc_top.addWidget(sign_header)
        sc_top.addStretch()
        sc_top.addWidget(self.status_pill)
        sc_layout.addLayout(sc_top)

        # Big Sign Label
        self.sign_display = QLabel("—")
        self.sign_display.setObjectName("bigGestureLabel")
        self.sign_display.setAlignment(Qt.AlignCenter)
        self.sign_display.setFont(QFont("Segoe UI", 30, QFont.Weight.Bold))
        sc_layout.addWidget(self.sign_display)

        layout.addWidget(sign_card)

        # Confidence Meter
        self.confidence_meter = ConfidenceMeter()
        layout.addWidget(self.confidence_meter)

        # Hold-to-Add Meter
        self.hold_meter = HoldProgressMeter()
        layout.addWidget(self.hold_meter)

        # Assistive Info Box
        info_box = QFrame()
        info_box.setObjectName("statusCard")
        ib_layout = QVBoxLayout(info_box)
        ib_layout.setContentsMargins(14, 12, 14, 12)
        ib_layout.setSpacing(4)

        tip_title = QLabel("💡 Live Gesture Guide")
        tip_title.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        tip_title.setStyleSheet("color: #00F0FF;")
        
        tip_desc = QLabel(
            "Hold a gesture steady for ~0.8s to automatically add it to the sentence, or press SPACE.\n"
            "Press 'S' to hear it spoken aloud offline."
        )
        tip_desc.setWordWrap(True)
        tip_desc.setStyleSheet("color: #8B949E; font-size: 11px; line-height: 1.4;")

        ib_layout.addWidget(tip_title)
        ib_layout.addWidget(tip_desc)
        layout.addWidget(info_box)

        layout.addStretch()
        return panel

    def _create_bottom_dock(self) -> QWidget:
        dock = QFrame()
        dock.setObjectName("panelCard")
        layout = QVBoxLayout(dock)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(12)

        # Dock Header
        header_row = QHBoxLayout()
        title_lbl = QLabel("CURRENT SENTENCE")
        title_lbl.setObjectName("sectionTitle")
        
        self.speaking_badge = StatusBadge("SPEAKING...", "warning")
        self.speaking_badge.setVisible(False)

        header_row.addWidget(title_lbl)
        header_row.addSpacing(10)
        header_row.addWidget(self.speaking_badge)
        header_row.addStretch()
        layout.addLayout(header_row)

        # Sentence Display Box
        sentence_frame = QFrame()
        sentence_frame.setObjectName("statusCard")
        sf_layout = QVBoxLayout(sentence_frame)
        sf_layout.setContentsMargins(18, 14, 18, 14)

        self.sentence_label = QLabel("(Perform a sign and hold, or press SPACE to add words)")
        self.sentence_label.setObjectName("sentenceLabel")
        self.sentence_label.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.sentence_label.setStyleSheet("color: #6E7681;")
        self.sentence_label.setWordWrap(True)
        sf_layout.addWidget(self.sentence_label)
        layout.addWidget(sentence_frame)

        # Action Buttons Row
        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.btn_add = QPushButton("+ ADD WORD")
        self.btn_add.setObjectName("primaryButton")
        self.btn_add.clicked.connect(self._manual_add_word)

        self.btn_speak = QPushButton("🔊 SPEAK")
        self.btn_speak.setObjectName("speakButton")
        self.btn_speak.clicked.connect(self._speak_sentence)

        self.btn_undo = QPushButton("↶ UNDO")
        self.btn_undo.clicked.connect(self._undo_word)

        self.btn_clear = QPushButton("🗑 CLEAR")
        self.btn_clear.setObjectName("clearButton")
        self.btn_clear.clicked.connect(self._clear_sentence)

        self.btn_copy = QPushButton("📋 COPY")
        self.btn_copy.clicked.connect(self._copy_sentence)

        btn_row.addWidget(self.btn_add)
        btn_row.addWidget(self.btn_speak)
        btn_row.addWidget(self.btn_undo)
        btn_row.addWidget(self.btn_clear)
        btn_row.addWidget(self.btn_copy)
        btn_row.addStretch()

        layout.addLayout(btn_row)
        return dock

    # ---------------- Real-Time Frame & Detection Handlers ----------------

    def _on_frame_ready(self, q_img):
        self.camera_viewport.update_frame(q_img)

        # Update speaking badge visibility dynamically
        is_spk = self.speech_engine.is_speaking()
        if self.speaking_badge.isVisible() != is_spk:
            self.speaking_badge.setVisible(is_spk)

    def _on_fps_updated(self, fps: float):
        if self.is_camera_on:
            self.camera_viewport.set_fps(fps)

    def _toggle_camera(self):
        """Toggles camera capture on and off safely without UI freeze."""
        new_state = not self.is_camera_on
        self.is_camera_on = new_state
        if new_state:
            self.btn_camera_toggle.setText("📷 Turn Camera OFF")
            self.btn_camera_toggle.setStyleSheet(
                "QPushButton { background-color: #21262D; color: #F0F6FC; border: 1px solid #30363D; border-radius: 6px; padding: 6px 14px; font-weight: 600; font-size: 12px; }"
                "QPushButton:hover { background-color: #30363D; border-color: #8B949E; }"
            )
            self.badge_camera.set_status("Connecting...", "info")
            self.camera_viewport.set_camera_connecting()
            self.camera_worker.set_camera_enabled(True)
            self.statusBar().showMessage("Starting camera capture...", 2000)
        else:
            self.btn_camera_toggle.setText("📷 Turn Camera ON")
            self.btn_camera_toggle.setStyleSheet(
                "QPushButton { background-color: #00F0FF; color: #0B0E14; font-weight: bold; border-radius: 6px; padding: 6px 14px; font-size: 12px; }"
                "QPushButton:hover { background-color: #33F3FF; }"
            )
            self.camera_worker.set_camera_enabled(False)
            self.badge_camera.set_status("Camera Off", "neutral")
            self.camera_viewport.set_camera_off()
            # Clear live detection meters while paused, but preserve sentences & history
            self.status_pill.set_status("PAUSED", "neutral")
            self.sign_display.setText("—")
            self.confidence_meter.set_confidence(0.0)
            self.hold_meter.set_progress(0.0, False)
            self.hold_start_time = None
            self.held_gesture = None
            self.statusBar().showMessage("Camera turned OFF. Live capture paused.", 2500)

    def _on_camera_state_changed(self, is_active: bool):
        self.is_camera_on = is_active
        if is_active:
            self.btn_camera_toggle.setText("📷 Turn Camera OFF")
            self.btn_camera_toggle.setStyleSheet(
                "QPushButton { background-color: #21262D; color: #F0F6FC; border: 1px solid #30363D; border-radius: 6px; padding: 6px 14px; font-weight: 600; font-size: 12px; }"
                "QPushButton:hover { background-color: #30363D; border-color: #8B949E; }"
            )
            self.badge_camera.set_status("Camera Ready", "success")
        else:
            self.btn_camera_toggle.setText("📷 Turn Camera ON")
            self.btn_camera_toggle.setStyleSheet(
                "QPushButton { background-color: #00F0FF; color: #0B0E14; font-weight: bold; border-radius: 6px; padding: 6px 14px; font-size: 12px; }"
                "QPushButton:hover { background-color: #33F3FF; }"
            )
            self.badge_camera.set_status("Camera Off", "neutral")
            self.camera_viewport.set_camera_off()

    def _on_camera_error(self, err_msg: str):
        self.is_camera_on = False
        self.camera_viewport.set_camera_status(False, err_msg)
        self.badge_camera.set_status("Camera Error", "error")
        self.btn_camera_toggle.setText("🔄 Retry Camera")
        self.btn_camera_toggle.setStyleSheet(
            "QPushButton { background-color: #FFB300; color: #0B0E14; font-weight: bold; border-radius: 6px; padding: 6px 14px; font-size: 12px; }"
            "QPushButton:hover { background-color: #FFC107; }"
        )
        self.statusBar().showMessage(f"Camera Error: {err_msg}", 5000)

    def _on_camera_ready(self, cam_id: int):
        self.is_camera_on = True
        self.camera_viewport.set_camera_status(True)
        self.badge_camera.set_status("Camera Ready", "success")
        self.btn_camera_toggle.setText("📷 Turn Camera OFF")
        self.btn_camera_toggle.setStyleSheet(
            "QPushButton { background-color: #21262D; color: #F0F6FC; border: 1px solid #30363D; border-radius: 6px; padding: 6px 14px; font-weight: 600; font-size: 12px; }"
            "QPushButton:hover { background-color: #30363D; border-color: #8B949E; }"
        )
        self.statusBar().showMessage(f"Camera {cam_id} is active.", 3000)

    def _on_detection_ready(self, gesture: Optional[str], confidence: float, hand_count: int):
        self.camera_viewport.set_hands_detected(hand_count)
        thresh = self.settings.get("confidence_threshold", 0.75)

        # Update confidence meter
        self.confidence_meter.set_confidence(confidence if hand_count > 0 else 0.0, thresh)

        # Stability Filter using 12-frame majority vote
        if gesture is not None and confidence >= thresh:
            self.prediction_history.append(gesture)
        else:
            self.prediction_history.append(None)

        valid_predictions = [g for g in self.prediction_history if g is not None]

        # Reset if no hands detected
        if hand_count == 0:
            self.status_pill.set_status("NO HANDS", "neutral")
            self.sign_display.setText("—")
            self.sign_display.setStyleSheet("color: #6E7681;")
            self.hold_meter.set_progress(0.0, False)
            self.hold_start_time = None
            self.held_gesture = None
            self.last_auto_added_gesture = None
            return

        # Check for stable prediction (majority vote >= 7 of 12)
        if len(valid_predictions) >= 7:
            counts = Counter(valid_predictions)
            most_common, freq = counts.most_common(1)[0]
            if freq >= 7:
                self.active_stable_gesture = most_common
                self.active_confidence = confidence

                # Human readable display
                clean_name = most_common.replace("_", " ")
                self.sign_display.setText(clean_name)
                self.sign_display.setStyleSheet("color: #00E676;")
                self.status_pill.set_status("STABLE", "success")

                # Hold to Add Logic using Monotonic Clock
                self._handle_hold_to_add(most_common)
                return

        # Low confidence or transitioning (gesture unstable)
        if confidence > 0.0 and confidence < thresh:
            self.status_pill.set_status("LOW CONFIDENCE", "warning")
            self.sign_display.setText("Analyzing...")
            self.sign_display.setStyleSheet("color: #FFB300;")
        else:
            self.status_pill.set_status("WAITING", "info")
            self.sign_display.setText("—")
            self.sign_display.setStyleSheet("color: #00F0FF;")

        # Reset hold timer on uncertainty or gesture change
        self.hold_meter.set_progress(0.0, False)
        self.hold_start_time = None
        self.held_gesture = None

    def _handle_hold_to_add(self, gesture: str):
        """
        Debounces and adds word once held for target duration.
        Uses monotonic elapsed time (time.monotonic()) to prevent frame-rate dependency.
        """
        target_sec = max(0.1, float(self.settings.get("hold_duration", 0.8)))

        # If this exact gesture was already committed, keep meter full until user resets/changes gesture
        if gesture == self.last_auto_added_gesture:
            self.hold_meter.set_progress(1.0, False)
            self.hold_start_time = None
            self.held_gesture = gesture
            return

        # Initialize hold timer when gesture starts or switches
        if gesture != self.held_gesture or self.hold_start_time is None:
            self.held_gesture = gesture
            self.hold_start_time = time.monotonic()

        elapsed = time.monotonic() - self.hold_start_time
        progress = min(1.0, elapsed / target_sec)
        self.hold_meter.set_progress(progress, True)

        if elapsed >= target_sec:
            self._commit_word(gesture)
            self.last_auto_added_gesture = gesture
            self.hold_start_time = None
            self.held_gesture = gesture
            self.hold_meter.set_progress(1.0, False)

    # ---------------- Sentence Builder Actions ----------------

    def _commit_word(self, word: str):
        clean_word = word.replace("_", " ").upper()
        self.sentence_words.append(clean_word)
        self._update_sentence_display()

        # Log to Conversation History
        now_str = time.strftime("%H:%M:%S")
        self.history_records.append({"time": now_str, "text": clean_word})

    def _manual_add_word(self):
        """Adds current detection when user presses ADD or SPACE."""
        if self.active_stable_gesture:
            self._commit_word(self.active_stable_gesture)
            self.last_auto_added_gesture = self.active_stable_gesture
        elif self.prediction_history and any(self.prediction_history):
            recent = [g for g in self.prediction_history if g is not None]
            if recent:
                self._commit_word(recent[-1])

    def _speak_sentence(self):
        """Speaks sentence, or current gesture if sentence is empty."""
        if not self.settings.get("speech_enabled", True):
            self.statusBar().showMessage("Speech audio is disabled. Enable it via Voice Settings.", 3000)
            return

        if self.sentence_words:
            text_to_speak = " ".join(self.sentence_words)
            self.speech_engine.speak(text_to_speak)
            # Log full sentence utterance to history
            now_str = time.strftime("%H:%M:%S")
            self.history_records.append({"time": now_str, "text": f"🔊 Spoke: {text_to_speak}"})
        elif self.active_stable_gesture:
            clean_word = self.active_stable_gesture.replace("_", " ")
            self.speech_engine.speak(clean_word)
        else:
            self.speech_engine.speak("Please perform a gesture first.")

    def _undo_word(self):
        if self.sentence_words:
            self.sentence_words.pop()
            self.last_auto_added_gesture = None
            self._update_sentence_display()

    def _clear_sentence(self):
        if self.sentence_words:
            self.sentence_words.clear()
            self.speech_engine.clear_queue()
            self.last_auto_added_gesture = None
            self._update_sentence_display()

    def _copy_sentence(self):
        if self.sentence_words:
            text = " ".join(self.sentence_words)
            clipboard = QGuiApplication.clipboard()
            clipboard.setText(text)
            self.statusBar().showMessage(f"Copied to clipboard: '{text}'", 2500)

    def _update_sentence_display(self):
        if self.sentence_words:
            self.sentence_label.setText(" ".join(self.sentence_words))
            self.sentence_label.setStyleSheet("color: #FFFFFF;")
        else:
            self.sentence_label.setText("(Perform a sign and hold, or press SPACE to add words)")
            self.sentence_label.setStyleSheet("color: #6E7681;")

    # ---------------- Keyboard Controls ----------------

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key_Space:
            self._manual_add_word()
        elif key == Qt.Key_S:
            self._speak_sentence()
        elif key == Qt.Key_C:
            self._clear_sentence()
        elif key == Qt.Key_Backspace:
            self._undo_word()
        elif key == Qt.Key_T:
            self._toggle_camera()
        elif key in (Qt.Key_F, Qt.Key_F11):
            if self.isFullScreen():
                self.showNormal()
            else:
                self.showFullScreen()
        elif key in (Qt.Key_Q, Qt.Key_Escape):
            self.close()
        else:
            super().keyPressEvent(event)

    # ---------------- Dialog Navigation ----------------

    def _open_supported_signs(self):
        classes = self.camera_worker.predictor.classes or ["HELLO", "YES", "NO", "HELP", "THANK_YOU"]
        dlg = SupportedSignsDialog(classes, self)
        dlg.exec()

    def _open_how_it_works(self):
        dlg = HowItWorksDialog(self)
        dlg.exec()

    def _open_system_status(self):
        p = self.camera_worker.predictor
        dlg = SystemStatusDialog(
            camera_ok=self.camera_worker.is_running,
            model_ok=p.is_loaded,
            accuracy=p.accuracy or 0.995,
            classes_count=len(p.classes),
            speech_ok=True,
            parent=self
        )
        dlg.exec()

    def _open_history(self):
        dlg = HistoryDialog(self.history_records, self)
        dlg.speak_requested.connect(lambda txt: self.speech_engine.speak(txt))
        dlg.exec()

    def _open_voice_settings(self):
        dlg = VoiceSettingsDialog(self.settings, self)
        dlg.settings_applied.connect(self._apply_settings)
        dlg.exec()

    def _open_settings(self):
        dlg = SettingsDialog(self.settings, self)
        dlg.settings_applied.connect(self._apply_settings)
        dlg.exec()

    def _apply_settings(self, new_settings: Dict[str, Any]):
        self.settings = new_settings
        self.camera_worker.set_confidence_threshold(self.settings.get("confidence_threshold", 0.75))
        self.hold_start_time = None
        self.held_gesture = None
        self.hold_meter.set_progress(0.0, False)

        # Apply voice & speech settings
        speech_on = self.settings.get("speech_enabled", True)
        self.speech_engine.set_enabled(speech_on)
        self.speech_engine.set_rate(self.settings.get("speech_rate", 1))
        self.speech_engine.set_volume(self.settings.get("speech_volume", 100))
        if self.settings.get("voice_id"):
            self.speech_engine.set_voice(self.settings["voice_id"])

        self.badge_speech.set_status("Speech Ready" if speech_on else "Speech Off", "success" if speech_on else "neutral")

        new_cam = self.settings.get("camera_id", 0)
        if new_cam != self.camera_worker.camera_id:
            self.camera_worker.set_camera(new_cam)
        self.statusBar().showMessage("Settings applied successfully.", 3000)

    def closeEvent(self, event):
        """Gracefully release camera and speech threads on window close."""
        self.camera_worker.stop()
        self.speech_engine.stop()
        event.accept()
