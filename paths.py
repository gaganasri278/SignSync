"""
SignSync - Path Resolution Utility
Provides reliable path resolution for bundled models, static assets, and writable user settings.
Works seamlessly across both normal Python development execution and PyInstaller bundles.
"""

import os
import sys


def get_project_root() -> str:
    """Returns the absolute root directory of the SignSync project."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(relative_path: str) -> str:
    """
    Resolves read-only application resources (model, assets, configs).
    When running in a PyInstaller bundle, resolves against sys._MEIPASS.
    When running from source, resolves against the project root directory.
    """
    if os.path.isabs(relative_path):
        return relative_path

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = sys._MEIPASS
    else:
        base_dir = get_project_root()

    return os.path.normpath(os.path.join(base_dir, relative_path))


def get_settings_path(filename: str = "settings.json") -> str:
    """
    Returns a persistent, writable path for user-editable settings.
    When frozen with PyInstaller, writes next to the executable.
    When running from source, writes in the project root directory.
    """
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = get_project_root()

    return os.path.normpath(os.path.join(base_dir, filename))


if __name__ == "__main__":
    print(f"Project root:  {get_project_root()}")
    print(f"Model path:    {get_resource_path('model/gesture_model.joblib')}")
    print(f"Settings path: {get_settings_path()}")
    print(f"Icon path:     {get_resource_path('assets/icon.png')}")
