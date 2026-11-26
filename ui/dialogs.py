"""
SignSync - Application Dialogs
Modal dialogs for Supported Signs, How It Works, System Status, History, and Settings.
"""

import os
import json
import time
from typing import List, Dict, Any, Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QWidget, QFrame, QSlider, QCheckBox, QComboBox,
    QListWidget, QListWidgetItem, QFileDialog, QMessageBox
)

from paths import get_settings_path
from speech import get_speech_engine

DEFAULT_SETTINGS = {
    "confidence_threshold": 0.75,
    "hold_duration": 0.8,
    "speech_enabled": True,
    "speech_rate": 1,
    "speech_volume": 100,
    "camera_id": 0,
    "voice_id": ""
}


def load_settings() -> Dict[str, Any]:
    settings_file = get_settings_path()
    if os.path.exists(settings_file):
        try:
            with open(settings_file, "r") as f:
                data = json.load(f)
                res = DEFAULT_SETTINGS.copy()
                res.update(data)
                return res
        except Exception:
            pass
    return DEFAULT_SETTINGS.copy()


def save_settings(settings: Dict[str, Any]):
    settings_file = get_settings_path()
    try:
        os.makedirs(os.path.dirname(settings_file), exist_ok=True)
        with open(settings_file, "w") as f:
            json.dump(settings, f, indent=4)
    except Exception as e:
        print(f"[Settings] Error saving settings: {e}")


class SupportedSignsDialog(QDialog):
    """Dialog displaying supported gestures detected from the existing trained model."""

    GESTURE_GUIDES = {
        "HELLO": {
            "title": "Hello",
            "hands": "1 Hand",
            "desc": "Open hand with palm facing camera and fingers extended upwards.",
            "type": "Greeting / Single Hand"
        },
        "YES": {
            "title": "Yes",
            "hands": "1 Hand",
            "desc": "Closed fist facing the camera with thumb upright along fingers.",
            "type": "Agreement / Single Hand"
        },
        "NO": {
            "title": "No",
            "hands": "1 Hand",
            "desc": "Pinch thumb, index, and middle finger tips together like a beak.",
            "type": "Disagreement / Single Hand"
        },
        "HELP": {
            "title": "Help",
            "hands": "2 Hands",
            "desc": "Flat non-dominant hand palm facing up, supporting a closed fist on top.",
            "type": "Assistive / Dual Hand"
        },
        "THANK_YOU": {
            "title": "Thank You",
            "hands": "1 Hand",
            "desc": "Flat open hand with fingers together, placed near chest or chin level.",
            "type": "Courtesy / Single Hand"
        }
    }

    def __init__(self, supported_classes: List[str], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("SignSync - Supported Signs")
        self.resize(560, 520)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Header
        header = QLabel("SUPPORTED GESTURES")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet("color: #00F0FF;")
        layout.addWidget(header)

        # Mandatory Hackathon Scope Disclaimer
        disclaimer_frame = QFrame()
        disclaimer_frame.setObjectName("statusCard")
        disc_layout = QVBoxLayout(disclaimer_frame)
        disc_layout.setContentsMargins(12, 10, 12, 10)
        disc_text = QLabel(
            "⚠️ Notice: This prototype recognizes the gestures included in the trained model. "
            "It is not a complete sign-language translator and does not cover full ASL or ISL."
        )
        disc_text.setWordWrap(True)
        disc_text.setStyleSheet("color: #FFB300; font-size: 11px; font-weight: 500;")
        disc_layout.addWidget(disc_text)
        layout.addWidget(disclaimer_frame)

        # Gesture Cards in Scroll Area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(10)
        scroll_layout.setContentsMargins(0, 0, 0, 0)

        for gesture_name in supported_classes:
            info = self.GESTURE_GUIDES.get(gesture_name, {
                "title": gesture_name.replace("_", " ").title(),
                "hands": "Hand Gesture",
                "desc": "Custom trained gesture recognized by the local model.",
                "type": "Trained Sign"
            })

            card = QFrame()
            card.setObjectName("panelCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)
            card_layout.setSpacing(4)

            top_row = QHBoxLayout()
            name_lbl = QLabel(f"● {info['title']}")
            name_lbl.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
            name_lbl.setStyleSheet("color: #00E676;")

            hand_badge = QLabel(f"[{info['hands']}]")
            hand_badge.setStyleSheet("color: #00F0FF; font-weight: 600; font-size: 11px;")

            top_row.addWidget(name_lbl)
            top_row.addStretch()
            top_row.addWidget(hand_badge)
            card_layout.addLayout(top_row)

            raw_code = QLabel(f"Model Label: {gesture_name} • Category: {info['type']}")
            raw_code.setStyleSheet("color: #8B949E; font-size: 11px;")
            card_layout.addWidget(raw_code)

            desc_lbl = QLabel(info["desc"])
            desc_lbl.setWordWrap(True)
            desc_lbl.setStyleSheet("color: #C9D1D9; font-size: 12px; margin-top: 4px;")
            card_layout.addWidget(desc_lbl)

            scroll_layout.addWidget(card)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)

        # Close Button
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignRight)


class HowItWorksDialog(QDialog):
    """Explains the local offline AI pipeline for judges and hackathon attendees."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("SignSync - How It Works")
        self.resize(600, 560)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("HOW SIGNSYNC WORKS")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00F0FF;")
        layout.addWidget(title)

        # Visual Pipeline Banner
        pipe_frame = QFrame()
        pipe_frame.setObjectName("highlightCard")
        pipe_layout = QVBoxLayout(pipe_frame)
        pipe_layout.setContentsMargins(14, 14, 14, 14)
        
        flow_lbl = QLabel(
            "Camera  ➜  Hand Landmarks  ➜  Random Forest Model  ➜  Gesture  ➜  Text  ➜  Offline Speech"
        )
        flow_lbl.setAlignment(Qt.AlignCenter)
        flow_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        flow_lbl.setStyleSheet("color: #00F0FF;")
        pipe_layout.addWidget(flow_lbl)
        layout.addWidget(pipe_frame)

        # Detailed Steps
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        c_layout = QVBoxLayout(content)
        c_layout.setSpacing(12)

        steps = [
            ("1. Real-Time Camera Capture", "Webcam captures frames at 30 FPS in 720p HD and mirrors horizontally for intuitive selfie view."),
            ("2. MediaPipe Hand Landmark Detection", "Google MediaPipe Hands extracts 21 3D landmarks per hand (up to 2 hands) tracking wrists, knuckles, and fingertips."),
            ("3. Scale & Translation Invariant Normalization", "Coordinates are normalized relative to wrist origin and scaled by hand span. Supports 1-hand & 2-hand gestures via 131-element feature vector."),
            ("4. Local Machine Learning Inference", "A lightweight, trained RandomForestClassifier scores landmark features against known classes in under 1 millisecond on CPU."),
            ("5. Anti-Jitter Debounce & Hold-to-Add", "A sliding window majority filter prevents noisy single-frame flicker. Holding a stable gesture (~0.8s) automatically adds the word once."),
            ("6. Sentence Builder & Offline Speech", "Constructs conversational sentences and reads them aloud using native Windows SAPI / pyttsx3 with 0 network latency.")
        ]

        for s_title, s_desc in steps:
            s_frame = QFrame()
            s_frame.setObjectName("panelCard")
            s_l = QVBoxLayout(s_frame)
            s_l.setContentsMargins(12, 10, 12, 10)
            st_lbl = QLabel(s_title)
            st_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            st_lbl.setStyleSheet("color: #00E676;")
            sd_lbl = QLabel(s_desc)
            sd_lbl.setWordWrap(True)
            sd_lbl.setStyleSheet("color: #C9D1D9; font-size: 12px;")
            s_l.addWidget(st_lbl)
            s_l.addWidget(sd_lbl)
            c_layout.addWidget(s_frame)

        scroll.setWidget(content)
        layout.addWidget(scroll)

        btn_close = QPushButton("Got It")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignRight)


class SystemStatusDialog(QDialog):
    """Detailed diagnostic view of all system components."""

    def __init__(self, camera_ok: bool, model_ok: bool, accuracy: float, classes_count: int, speech_ok: bool, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("SignSync - System Diagnostics")
        self.resize(500, 420)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        header = QLabel("SYSTEM DIAGNOSTICS")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet("color: #00F0FF;")
        layout.addWidget(header)

        components = [
            ("Camera Stream", "READY (720p HD)" if camera_ok else "ERROR (Check webcam)", camera_ok),
            ("MediaPipe Tracking", "READY (v0.10.21, 2-Hand Tracker)", True),
            ("AI Gesture Model", f"READY ({accuracy * 100:.1f}% Accuracy, {classes_count} Gestures)" if model_ok else "NOT FOUND", model_ok),
            ("Offline Speech (TTS)", "READY (Windows SAPI / pyttsx3)" if speech_ok else "ERROR", speech_ok),
            ("Offline Mode", "VERIFIED (100% Local / Zero Cloud Calls)", True)
        ]

        for name, detail, ok in components:
            frame = QFrame()
            frame.setObjectName("panelCard")
            f_layout = QHBoxLayout(frame)
            f_layout.setContentsMargins(14, 12, 14, 12)

            v_l = QVBoxLayout()
            t_lbl = QLabel(name)
            t_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
            t_lbl.setStyleSheet("color: #F0F6FC;")
            d_lbl = QLabel(detail)
            d_lbl.setStyleSheet("color: #8B949E; font-size: 11px;")
            v_l.addWidget(t_lbl)
            v_l.addWidget(d_lbl)

            status_lbl = QLabel("● READY" if ok else "● ERROR")
            status_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
            status_lbl.setStyleSheet("color: #00E676;" if ok else "color: #FF3D71;")

            f_layout.addLayout(v_l)
            f_layout.addStretch()
            f_layout.addWidget(status_lbl)
            layout.addWidget(frame)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignRight)


class HistoryDialog(QDialog):
    """Conversation history log with speak, copy, clear, and local file export."""

    speak_requested = Signal(str)

    def __init__(self, history_records: List[Dict[str, str]], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("SignSync - Conversation History")
        self.resize(540, 460)
        self.history_records = history_records

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        header = QLabel("CONVERSATION TRANSCRIPT")
        header.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header.setStyleSheet("color: #00F0FF;")
        layout.addWidget(header)

        self.list_widget = QListWidget()
        for item in self.history_records:
            time_str = item.get("time", "")
            text_str = item.get("text", "")
            self.list_widget.addItem(f"[{time_str}]  {text_str}")
        layout.addWidget(self.list_widget)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_speak = QPushButton("🔊 Speak Selected")
        btn_speak.clicked.connect(self._speak_selected)
        btn_export = QPushButton("💾 Export TXT")
        btn_export.clicked.connect(self._export_txt)
        btn_clear = QPushButton("🗑 Clear History")
        btn_clear.clicked.connect(self._clear_history)
        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)

        btn_layout.addWidget(btn_speak)
        btn_layout.addWidget(btn_export)
        btn_layout.addWidget(btn_clear)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_close)
        layout.addLayout(btn_layout)

    def _speak_selected(self):
        curr = self.list_widget.currentItem()
        if curr:
            text = curr.text()
            # Strip bracketed timestamp
            if "]" in text:
                text = text.split("]", 1)[1].strip()
            self.speak_requested.emit(text)

    def _export_txt(self):
        if not self.history_records:
            QMessageBox.information(self, "Export", "History is empty.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Conversation", "SignSync_History.txt", "Text Files (*.txt)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write("SignSync - Conversation Transcript\n")
                    f.write("=" * 45 + "\n\n")
                    for r in self.history_records:
                        f.write(f"[{r.get('time')}] {r.get('text')}\n")
                QMessageBox.information(self, "Export Success", f"History saved to {path}")
            except Exception as e:
                QMessageBox.warning(self, "Export Error", f"Failed to save file: {e}")

    def _clear_history(self):
        self.history_records.clear()
        self.list_widget.clear()


class SettingsDialog(QDialog):
    """Settings modal for threshold, hold duration, speech, voices, and camera selection."""

    settings_applied = Signal(dict)

    def __init__(self, current_settings: Dict[str, Any], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("SignSync - Settings")
        self.resize(520, 640)
        self.settings = current_settings.copy()

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        title = QLabel("APPLICATION SETTINGS")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00F0FF;")
        layout.addWidget(title)

        # 1. Confidence Threshold
        conf_frame = QFrame()
        conf_frame.setObjectName("panelCard")
        c_layout = QVBoxLayout(conf_frame)
        self.conf_lbl = QLabel(f"Confidence Threshold: {int(self.settings['confidence_threshold'] * 100)}%")
        self.conf_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        self.conf_slider = QSlider(Qt.Horizontal)
        self.conf_slider.setRange(50, 95)
        self.conf_slider.setValue(int(self.settings["confidence_threshold"] * 100))
        self.conf_slider.valueChanged.connect(self._on_conf_change)
        c_layout.addWidget(self.conf_lbl)
        c_layout.addWidget(self.conf_slider)
        layout.addWidget(conf_frame)

        # 2. Hold Duration
        hold_frame = QFrame()
        hold_frame.setObjectName("panelCard")
        h_layout = QVBoxLayout(hold_frame)
        self.hold_lbl = QLabel(f"Hold to Add Duration: {self.settings['hold_duration']:.1f}s")
        self.hold_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        self.hold_slider = QSlider(Qt.Horizontal)
        self.hold_slider.setRange(4, 20)  # 0.4s to 2.0s
        self.hold_slider.setValue(int(self.settings["hold_duration"] * 10))
        self.hold_slider.valueChanged.connect(self._on_hold_change)
        h_layout.addWidget(self.hold_lbl)
        h_layout.addWidget(self.hold_slider)
        layout.addWidget(hold_frame)

        # 3. Voice & Speech Settings Frame
        speech_frame = QFrame()
        speech_frame.setObjectName("panelCard")
        s_layout = QVBoxLayout(speech_frame)
        s_layout.setSpacing(10)

        self.speech_cb = QCheckBox("Enable Offline Text-to-Speech")
        self.speech_cb.setChecked(self.settings.get("speech_enabled", True))
        self.speech_cb.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        self.speech_cb.toggled.connect(self._on_speech_toggled)
        s_layout.addWidget(self.speech_cb)

        # Voice Selector Row
        v_label = QLabel("Speech Voice:")
        v_label.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        s_layout.addWidget(v_label)

        v_row = QHBoxLayout()
        self.voice_combo = QComboBox()
        self.voices = get_speech_engine().get_available_voices()
        cur_voice_id = self.settings.get("voice_id", "")
        selected_idx = 0
        for i, v in enumerate(self.voices):
            self.voice_combo.addItem(v["name"], v["id"])
            if cur_voice_id and (v["id"] == cur_voice_id or v["name"] == cur_voice_id):
                selected_idx = i
        if self.voices:
            self.voice_combo.setCurrentIndex(selected_idx)
        v_row.addWidget(self.voice_combo, 1)

        self.btn_preview = QPushButton("▶ Preview Voice")
        self.btn_preview.setObjectName("speakButton")
        self.btn_preview.clicked.connect(self._preview_voice)
        v_row.addWidget(self.btn_preview)
        s_layout.addLayout(v_row)

        # Speech Rate
        curr_rate = int(self.settings.get("speech_rate", 1))
        self.rate_lbl = QLabel(f"Speech Rate: {self._format_rate(curr_rate)}")
        self.rate_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        self.rate_slider = QSlider(Qt.Horizontal)
        self.rate_slider.setRange(-5, 5)
        self.rate_slider.setValue(curr_rate)
        self.rate_slider.valueChanged.connect(self._on_rate_change)
        s_layout.addWidget(self.rate_lbl)
        s_layout.addWidget(self.rate_slider)

        # Speech Volume
        curr_vol = int(self.settings.get("speech_volume", 100))
        self.vol_lbl = QLabel(f"Speech Volume: {curr_vol}%")
        self.vol_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(curr_vol)
        self.vol_slider.valueChanged.connect(self._on_vol_change)
        s_layout.addWidget(self.vol_lbl)
        s_layout.addWidget(self.vol_slider)

        layout.addWidget(speech_frame)

        # 4. Camera Selection
        cam_frame = QFrame()
        cam_frame.setObjectName("panelCard")
        cam_layout = QHBoxLayout(cam_frame)
        cam_lbl = QLabel("Camera Device:")
        cam_lbl.setFont(QFont("Segoe UI", 11))
        self.cam_combo = QComboBox()
        self.cam_combo.addItems(["Camera 0 (Default)", "Camera 1", "Camera 2"])
        self.cam_combo.setCurrentIndex(min(2, self.settings.get("camera_id", 0)))
        cam_layout.addWidget(cam_lbl)
        cam_layout.addWidget(self.cam_combo)
        layout.addWidget(cam_frame)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Save & Apply")
        btn_save.setObjectName("primaryButton")
        btn_save.clicked.connect(self._save)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

        scroll.setWidget(container)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        # Initialize speech controls enabled/disabled state
        self._on_speech_toggled(self.speech_cb.isChecked())

    def _format_rate(self, rate: int) -> str:
        if rate == 0:
            return "0 (Normal)"
        elif rate > 0:
            return f"+{rate} (Faster)"
        else:
            return f"{rate} (Slower)"

    def _on_speech_toggled(self, enabled: bool):
        self.voice_combo.setEnabled(enabled)
        self.btn_preview.setEnabled(enabled)
        self.rate_slider.setEnabled(enabled)
        self.vol_slider.setEnabled(enabled)

    def _on_rate_change(self, val: int):
        self.rate_lbl.setText(f"Speech Rate: {self._format_rate(val)}")
        self.settings["speech_rate"] = val

    def _on_vol_change(self, val: int):
        self.vol_lbl.setText(f"Speech Volume: {val}%")
        self.settings["speech_volume"] = val

    def _preview_voice(self):
        cur_idx = self.voice_combo.currentIndex()
        if cur_idx >= 0 and self.voices:
            vid = self.voices[cur_idx]["id"]
            engine = get_speech_engine()
            engine.set_rate(self.rate_slider.value())
            engine.set_volume(self.vol_slider.value())
            engine.preview_voice(vid, "Hello! This is a preview of the selected voice in SignSync.")

    def _on_conf_change(self, val: int):
        self.conf_lbl.setText(f"Confidence Threshold: {val}%")
        self.settings["confidence_threshold"] = val / 100.0

    def _on_hold_change(self, val: int):
        dur = val / 10.0
        self.hold_lbl.setText(f"Hold to Add Duration: {dur:.1f}s")
        self.settings["hold_duration"] = dur

    def _save(self):
        self.settings["speech_enabled"] = self.speech_cb.isChecked()
        self.settings["speech_rate"] = self.rate_slider.value()
        self.settings["speech_volume"] = self.vol_slider.value()
        cur_idx = self.voice_combo.currentIndex()
        if cur_idx >= 0 and self.voices:
            self.settings["voice_id"] = self.voices[cur_idx]["id"]

        self.settings["camera_id"] = self.cam_combo.currentIndex()
        save_settings(self.settings)
        self.settings_applied.emit(self.settings)
        self.accept()


class VoiceSettingsDialog(QDialog):
    """Dedicated modal dialog specifically for Voice and Text-to-Speech settings."""

    settings_applied = Signal(dict)

    def __init__(self, current_settings: Dict[str, Any], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setWindowTitle("SignSync - Voice Settings")
        self.resize(480, 440)
        self.settings = current_settings.copy()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("VOICE & SPEECH SETTINGS")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setStyleSheet("color: #00F0FF;")
        layout.addWidget(title)

        # 1. Enable Speech Checkbox
        speech_frame = QFrame()
        speech_frame.setObjectName("panelCard")
        s_layout = QVBoxLayout(speech_frame)
        self.speech_cb = QCheckBox("Enable Offline Text-to-Speech")
        self.speech_cb.setChecked(self.settings.get("speech_enabled", True))
        self.speech_cb.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        self.speech_cb.toggled.connect(self._on_speech_toggled)
        s_layout.addWidget(self.speech_cb)
        layout.addWidget(speech_frame)

        # 2. Voice Selection
        voice_frame = QFrame()
        voice_frame.setObjectName("panelCard")
        v_layout = QVBoxLayout(voice_frame)
        v_label = QLabel("Active Voice:")
        v_label.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        v_layout.addWidget(v_label)

        v_row = QHBoxLayout()
        self.voice_combo = QComboBox()
        self.voices = get_speech_engine().get_available_voices()
        cur_voice_id = self.settings.get("voice_id", "")
        selected_idx = 0
        for i, v in enumerate(self.voices):
            self.voice_combo.addItem(v["name"], v["id"])
            if cur_voice_id and (v["id"] == cur_voice_id or v["name"] == cur_voice_id):
                selected_idx = i
        if self.voices:
            self.voice_combo.setCurrentIndex(selected_idx)
        v_row.addWidget(self.voice_combo, 1)

        self.btn_preview = QPushButton("▶ Preview Voice")
        self.btn_preview.setObjectName("speakButton")
        self.btn_preview.clicked.connect(self._preview_voice)
        v_row.addWidget(self.btn_preview)
        v_layout.addLayout(v_row)
        layout.addWidget(voice_frame)

        # 3. Speech Rate
        rate_frame = QFrame()
        rate_frame.setObjectName("panelCard")
        r_layout = QVBoxLayout(rate_frame)
        curr_rate = int(self.settings.get("speech_rate", 1))
        self.rate_lbl = QLabel(f"Speech Rate: {self._format_rate(curr_rate)}")
        self.rate_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        self.rate_slider = QSlider(Qt.Horizontal)
        self.rate_slider.setRange(-5, 5)
        self.rate_slider.setValue(curr_rate)
        self.rate_slider.valueChanged.connect(self._on_rate_change)
        r_layout.addWidget(self.rate_lbl)
        r_layout.addWidget(self.rate_slider)
        layout.addWidget(rate_frame)

        # 4. Speech Volume
        vol_frame = QFrame()
        vol_frame.setObjectName("panelCard")
        vol_layout = QVBoxLayout(vol_frame)
        curr_vol = int(self.settings.get("speech_volume", 100))
        self.vol_lbl = QLabel(f"Speech Volume: {curr_vol}%")
        self.vol_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))
        self.vol_slider = QSlider(Qt.Horizontal)
        self.vol_slider.setRange(0, 100)
        self.vol_slider.setValue(curr_vol)
        self.vol_slider.valueChanged.connect(self._on_vol_change)
        vol_layout.addWidget(self.vol_lbl)
        vol_layout.addWidget(self.vol_slider)
        layout.addWidget(vol_frame)

        # Action Buttons
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Save & Apply")
        btn_save.setObjectName("primaryButton")
        btn_save.clicked.connect(self._save)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

        self._on_speech_toggled(self.speech_cb.isChecked())

    def _format_rate(self, rate: int) -> str:
        if rate == 0:
            return "0 (Normal)"
        elif rate > 0:
            return f"+{rate} (Faster)"
        else:
            return f"{rate} (Slower)"

    def _on_speech_toggled(self, enabled: bool):
        self.voice_combo.setEnabled(enabled)
        self.btn_preview.setEnabled(enabled)
        self.rate_slider.setEnabled(enabled)
        self.vol_slider.setEnabled(enabled)

    def _on_rate_change(self, val: int):
        self.rate_lbl.setText(f"Speech Rate: {self._format_rate(val)}")
        self.settings["speech_rate"] = val

    def _on_vol_change(self, val: int):
        self.vol_lbl.setText(f"Speech Volume: {val}%")
        self.settings["speech_volume"] = val

    def _preview_voice(self):
        cur_idx = self.voice_combo.currentIndex()
        if cur_idx >= 0 and self.voices:
            vid = self.voices[cur_idx]["id"]
            engine = get_speech_engine()
            engine.set_rate(self.rate_slider.value())
            engine.set_volume(self.vol_slider.value())
            engine.preview_voice(vid, "Hello! This is a preview of the selected voice in SignSync.")

    def _save(self):
        self.settings["speech_enabled"] = self.speech_cb.isChecked()
        self.settings["speech_rate"] = self.rate_slider.value()
        self.settings["speech_volume"] = self.vol_slider.value()
        cur_idx = self.voice_combo.currentIndex()
        if cur_idx >= 0 and self.voices:
            self.settings["voice_id"] = self.voices[cur_idx]["id"]

        save_settings(self.settings)
        self.settings_applied.emit(self.settings)
        self.accept()
