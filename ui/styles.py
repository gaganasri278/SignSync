"""
SignSync - Desktop UI Stylesheet & Theme Palette
Provides a sleek, modern Windows-style dark theme for assistive technology.
"""

DARK_THEME_QSS = """
/* Global Window & Widget Defaults */
QWidget {
    background-color: #0D1117;
    color: #E6EDF3;
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    font-size: 13px;
    selection-background-color: #00F0FF;
    selection-color: #0D1117;
}

QMainWindow {
    background-color: #0D1117;
}

/* Scrollbars */
QScrollBar:vertical {
    background: #161B22;
    width: 8px;
    margin: 0px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #30363D;
    min-height: 20px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #00F0FF;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

/* Card Containers */
QFrame#panelCard {
    background-color: #161B22;
    border: 1px solid #30363D;
    border-radius: 12px;
}

QFrame#highlightCard {
    background-color: #1A212D;
    border: 1px solid #00F0FF;
    border-radius: 12px;
}

QFrame#statusCard {
    background-color: #111620;
    border: 1px solid #21262D;
    border-radius: 8px;
}

/* Buttons */
QPushButton {
    background-color: #21262D;
    color: #F0F6FC;
    border: 1px solid #30363D;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 13px;
}
QPushButton:hover {
    background-color: #30363D;
    border-color: #00F0FF;
    color: #FFFFFF;
}
QPushButton:pressed {
    background-color: #161B22;
}
QPushButton:disabled {
    background-color: #161B22;
    color: #484F58;
    border-color: #21262D;
}

/* Primary Action Buttons */
QPushButton#primaryButton {
    background-color: #0084FF;
    color: #FFFFFF;
    border: 1px solid #00B4FF;
    border-radius: 8px;
    font-size: 14px;
    font-weight: bold;
    padding: 10px 20px;
}
QPushButton#primaryButton:hover {
    background-color: #00A2FF;
    border-color: #00F0FF;
}

/* Accent Buttons */
QPushButton#speakButton {
    background-color: #1B4D3E;
    color: #00E676;
    border: 1px solid #00E676;
    border-radius: 8px;
    font-size: 14px;
    font-weight: bold;
    padding: 10px 20px;
}
QPushButton#speakButton:hover {
    background-color: #00E676;
    color: #0D1117;
}

QPushButton#clearButton {
    background-color: #3E1B24;
    color: #FF5252;
    border: 1px solid #FF5252;
    border-radius: 8px;
    padding: 10px 18px;
    font-weight: bold;
}
QPushButton#clearButton:hover {
    background-color: #FF5252;
    color: #FFFFFF;
}

/* Tool Buttons / Header Navigation */
QToolButton {
    background-color: transparent;
    color: #C9D1D9;
    border: 1px solid transparent;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 500;
}
QToolButton:hover {
    background-color: #21262D;
    border-color: #30363D;
    color: #00F0FF;
}

/* Progress Bars */
QProgressBar {
    background-color: #21262D;
    border: 1px solid #30363D;
    border-radius: 6px;
    text-align: center;
    color: #FFFFFF;
    font-weight: 600;
    font-size: 11px;
}
QProgressBar::chunk {
    background-color: #00E676;
    border-radius: 5px;
}
QProgressBar#holdBar::chunk {
    background-color: #00F0FF;
}

/* Sliders */
QSlider::groove:horizontal {
    height: 6px;
    background: #21262D;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: #00F0FF;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #FFFFFF;
    border: 2px solid #00F0FF;
    width: 16px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 8px;
}
QSlider::handle:horizontal:hover {
    background: #00F0FF;
}

/* ComboBox */
QComboBox {
    background-color: #21262D;
    border: 1px solid #30363D;
    border-radius: 6px;
    padding: 6px 12px;
    color: #F0F6FC;
}
QComboBox:hover {
    border-color: #00F0FF;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #161B22;
    border: 1px solid #30363D;
    selection-background-color: #00F0FF;
    selection-color: #0D1117;
}

/* Dialog Styling */
QDialog {
    background-color: #0D1117;
}

/* Text & History Displays */
QTextEdit, QListWidget {
    background-color: #161B22;
    border: 1px solid #30363D;
    border-radius: 8px;
    padding: 8px;
    color: #F0F6FC;
}

/* Labels */
QLabel#headerTitle {
    color: #00F0FF;
    font-size: 20px;
    font-weight: bold;
    letter-spacing: 0.5px;
}

QLabel#headerSubtitle {
    color: #8B949E;
    font-size: 12px;
    font-weight: 500;
}

QLabel#sectionTitle {
    color: #C9D1D9;
    font-size: 14px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
}

QLabel#bigGestureLabel {
    color: #00E676;
    font-size: 32px;
    font-weight: bold;
    padding: 4px;
}

QLabel#sentenceLabel {
    color: #FFFFFF;
    font-size: 24px;
    font-weight: 600;
    line-height: 1.4;
}

QLabel#footerInfo {
    color: #6E7681;
    font-size: 11px;
}
"""
