# -*- mode: python ; coding: utf-8 -*-
"""
SignSync - PyInstaller Build Specification
Packages SignSync into a standalone Windows desktop executable (SignSync.exe).
Collects MediaPipe binary graphs, assets, and the trained model.
"""

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect MediaPipe binary protobuf models & assets
mediapipe_datas = collect_data_files('mediapipe')

added_datas = [
    ('model/gesture_model.joblib', 'model'),
    ('assets/icon.png', 'assets'),
    ('assets/logo.png', 'assets'),
] + mediapipe_datas

added_hiddenimports = [
    'sklearn.ensemble._forest',
    'sklearn.tree._classes',
    'sklearn.utils._typedefs',
    'win32com.client',
    'pythoncom',
    'pyttsx3.drivers',
    'pyttsx3.drivers.sapi5',
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
] + collect_submodules('mediapipe')

a = Analysis(
    ['app.py'],
    pathex=['.'],
    binaries=[],
    datas=added_datas,
    hiddenimports=added_hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['matplotlib', 'scipy.spatial.cKDTree'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SignSync',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Windowed GUI mode (no black console box)
    icon='assets/icon.png',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SignSync',
)
