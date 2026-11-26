"""
SignSync - Desktop Application Entry Point
Launches the modern PySide6 assistive technology application.
"""

import sys
import os
import argparse
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from paths import get_resource_path
from ui.styles import DARK_THEME_QSS
from ui.main_window import SignSyncMainWindow


def main():
    parser = argparse.ArgumentParser(description="SignSync - Offline AI Hand Gesture Recognition & Speech")
    parser.add_argument("--fullscreen", action="store_true", help="Start application in fullscreen mode")
    parser.add_argument("--camera", type=int, default=None, help="Camera device index (e.g. 0, 1)")
    parser.add_argument("--threshold", type=float, default=None, help="Confidence threshold between 0.0 and 1.0 (e.g. 0.75)")
    args = parser.parse_args()

    # Validate CLI Arguments
    if args.camera is not None and args.camera < 0:
        parser.error("Camera index must be a non-negative integer (>= 0).")

    if args.threshold is not None and not (0.0 <= args.threshold <= 1.0):
        parser.error("Confidence threshold must be a float between 0.0 and 1.0 (e.g. 0.75).")

    # Enable High DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("SignSync")
    app.setApplicationDisplayName("SignSync — Sign Language → Text → Speech")

    # Set Application Icon using reliable path resolution
    icon_path = get_resource_path("assets/icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # Apply Dark Theme Stylesheet
    app.setStyleSheet(DARK_THEME_QSS)

    window = SignSyncMainWindow(
        camera_id=args.camera,
        confidence_threshold=args.threshold,
        fullscreen=args.fullscreen
    )

    if args.fullscreen:
        window.showFullScreen()
    else:
        window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
