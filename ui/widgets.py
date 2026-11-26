"""
SignSync - Reusable UI Components
Custom widgets for badges, meters, camera viewport, detection cards, and sentence builder.
"""

from typing import Optional
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QFont, QPainter, QImage, QPixmap
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QProgressBar, QHBoxLayout,
    QVBoxLayout, QFrame, QGraphicsDropShadowEffect
)


class StatusBadge(QFrame):
    """Pill-shaped status badge with glowing dot."""

    def __init__(self, text: str = "Ready", status_type: str = "success", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("statusBadge")
        self.setFrameShape(QFrame.StyledPanel)

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(8, 4, 10, 4)
        self.layout.setSpacing(6)

        self.dot_label = QLabel("●")
        self.dot_label.setFont(QFont("Segoe UI", 10))

        self.text_label = QLabel(text)
        self.text_label.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))

        self.layout.addWidget(self.dot_label)
        self.layout.addWidget(self.text_label)

        self.set_status(text, status_type)

    def set_status(self, text: str, status_type: str = "success"):
        self.text_label.setText(text)
        colors = {
            "success": ("#00E676", "#10281E", "#00E676"),
            "warning": ("#FFB300", "#2C2010", "#FFB300"),
            "error":   ("#FF3D71", "#2D1219", "#FF3D71"),
            "info":    ("#00F0FF", "#112433", "#00F0FF"),
            "neutral": ("#8B949E", "#1F242C", "#30363D"),
        }
        fg, bg, border = colors.get(status_type, colors["neutral"])
        self.dot_label.setStyleSheet(f"color: {fg}; background: transparent;")
        self.text_label.setStyleSheet(f"color: {fg}; background: transparent;")
        self.setStyleSheet(
            f"QFrame#statusBadge {{ background-color: {bg}; border: 1px solid {border}; border-radius: 12px; }}"
        )


class ConfidenceMeter(QWidget):
    """Sleek confidence percentage display with color-coded progress bar."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        layout.setSpacing(4)

        header_layout = QHBoxLayout()
        self.title_label = QLabel("CONFIDENCE")
        self.title_label.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.title_label.setStyleSheet("color: #8B949E; letter-spacing: 0.5px;")

        self.val_label = QLabel("0.0%")
        self.val_label.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        self.val_label.setStyleSheet("color: #F0F6FC;")

        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.val_label)
        layout.addLayout(header_layout)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        layout.addWidget(self.bar)

        self.threshold_label = QLabel("Threshold: 75%")
        self.threshold_label.setFont(QFont("Segoe UI", 8))
        self.threshold_label.setStyleSheet("color: #6E7681;")
        layout.addWidget(self.threshold_label)

    def set_confidence(self, conf: float, threshold: float = 0.75):
        pct = int(conf * 100)
        self.val_label.setText(f"{conf * 100:.1f}%")
        self.bar.setValue(pct)
        self.threshold_label.setText(f"Threshold: {int(threshold * 100)}%")

        if conf >= threshold:
            chunk_color = "#00E676"  # Bright Green
            self.val_label.setStyleSheet("color: #00E676;")
        elif conf >= 0.5:
            chunk_color = "#FFB300"  # Amber
            self.val_label.setStyleSheet("color: #FFB300;")
        else:
            chunk_color = "#FF3D71"  # Coral
            self.val_label.setStyleSheet("color: #8B949E;")

        self.bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: #21262D;
                border: 1px solid #30363D;
                border-radius: 4px;
            }}
            QProgressBar::chunk {{
                background-color: {chunk_color};
                border-radius: 3px;
            }}
        """)


class HoldProgressMeter(QWidget):
    """Displays hold-to-add lock-in progress."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(3)

        header_layout = QHBoxLayout()
        self.label = QLabel("HOLD TO ADD")
        self.label.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.label.setStyleSheet("color: #8B949E; letter-spacing: 0.5px;")

        self.status_label = QLabel("Ready")
        self.status_label.setFont(QFont("Segoe UI", 9))
        self.status_label.setStyleSheet("color: #00F0FF;")

        header_layout.addWidget(self.label)
        header_layout.addStretch()
        header_layout.addWidget(self.status_label)
        layout.addLayout(header_layout)

        self.bar = QProgressBar()
        self.bar.setObjectName("holdBar")
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(6)
        layout.addWidget(self.bar)

    def set_progress(self, progress: float, is_holding: bool = False):
        pct = int(progress * 100)
        self.bar.setValue(pct)
        if pct >= 100:
            self.status_label.setText("Added!")
            self.status_label.setStyleSheet("color: #00E676; font-weight: bold;")
        elif is_holding:
            self.status_label.setText(f"{pct}%")
            self.status_label.setStyleSheet("color: #00F0FF;")
        else:
            self.status_label.setText("Ready")
            self.status_label.setStyleSheet("color: #6E7681;")


class CameraViewport(QFrame):
    """High-contrast video display frame with overlay badges."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("panelCard")
        self.setMinimumSize(480, 360)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(8)

        # Top Overlay Strip
        top_strip = QHBoxLayout()
        self.status_badge = StatusBadge("CAMERA ACTIVE", "success")
        self.hand_badge = StatusBadge("Hands: 0/2", "neutral")
        self.fps_badge = StatusBadge("30 FPS", "info")

        top_strip.addWidget(self.status_badge)
        top_strip.addWidget(self.hand_badge)
        top_strip.addStretch()
        top_strip.addWidget(self.fps_badge)
        main_layout.addLayout(top_strip)

        # Video Frame Label
        self.video_label = QLabel()
        self.video_label.setAlignment(Qt.AlignCenter)
        self.video_label.setStyleSheet(
            "background-color: #0B0E14; border-radius: 8px; border: 1px solid #21262D;"
        )
        self.video_label.setText("Initializing Camera & MediaPipe...")
        self.video_label.setFont(QFont("Segoe UI", 12))
        main_layout.addWidget(self.video_label, 1)

        # Bottom Privacy & Resolution Bar
        bottom_strip = QHBoxLayout()
        privacy_label = QLabel("🔒 Camera processing performed locally on this device")
        privacy_label.setStyleSheet("color: #6E7681; font-size: 11px;")
        
        self.res_label = QLabel("1280x720 HD")
        self.res_label.setStyleSheet("color: #6E7681; font-size: 11px;")

        bottom_strip.addWidget(privacy_label)
        bottom_strip.addStretch()
        bottom_strip.addWidget(self.res_label)
        main_layout.addLayout(bottom_strip)

    def update_frame(self, q_img: QImage):
        """Displays the frame scaled to fit label while maintaining aspect ratio."""
        if q_img.isNull():
            return
        pixmap = QPixmap.fromImage(q_img)
        scaled_pixmap = pixmap.scaled(
            self.video_label.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        self.video_label.setPixmap(scaled_pixmap)

    def set_camera_status(self, is_active: bool, error_msg: Optional[str] = None):
        if is_active:
            self.status_badge.set_status("CAMERA ACTIVE", "success")
        else:
            msg = error_msg or "CAMERA ERROR"
            self.status_badge.set_status("CAMERA ERROR", "error")
            self.video_label.clear()
            self.video_label.setText(f"⚠ Camera Error\n\n{msg}\nPlease verify webcam is connected and click 'Turn Camera ON' or [T].")

    def set_camera_off(self):
        """Updates viewport to clear display and show Camera Off standby state."""
        self.status_badge.set_status("CAMERA OFF", "neutral")
        self.hand_badge.set_status("Hands: 0/2", "neutral")
        self.fps_badge.set_status("0 FPS", "neutral")
        self.video_label.clear()
        self.video_label.setText(
            "📷 Camera is Turned Off\n\nLive capture and gesture recognition paused.\n"
            "Click 'Turn Camera ON' or press [T] to resume."
        )

    def set_camera_connecting(self):
        """Displays connecting status while camera initializes."""
        self.status_badge.set_status("CONNECTING...", "info")
        self.video_label.clear()
        self.video_label.setText("Initializing Camera & MediaPipe...")

    def set_hands_detected(self, count: int):
        status_type = "success" if count > 0 else "neutral"
        label = f"{count} Hand" if count == 1 else f"{count} Hands"
        self.hand_badge.set_status(label, status_type)

    def set_fps(self, fps: float):
        self.fps_badge.set_status(f"{int(fps)} FPS", "info")
