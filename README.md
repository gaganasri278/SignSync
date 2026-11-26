# SignSync — Assistive AI Hand Gesture Recognition & Offline Speech

[![Platform: Windows](https://img.shields.io/badge/Platform-Windows-0078D6?style=flat&logo=windows)](https://microsoft.com)
[![Python: 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python)](https://python.org)
[![UI: PySide6](https://img.shields.io/badge/UI-PySide6%20(Qt)-41CD52?style=flat&logo=qt)](https://qt.io)
[![100% Offline](https://img.shields.io/badge/Runtime-100%25%20Offline-00E676?style=flat)]()

> **"Sign Language → Text → Speech"**  
> A high-performance, completely offline Windows desktop application that captures hand gestures in real time using your webcam, recognizes gestures using a trained machine learning model, constructs conversational sentences, and reads them aloud using native offline speech synthesis.

---

## ⚠️ Important Scope & Disclaimer

> [!NOTE]
> **Prototype Scope**: SignSync is an assistive technology hackathon prototype that detects **the specific hand gestures included in the local trained model**.  
> It is **NOT** a full sign-language translator and does not claim full coverage of American Sign Language (ASL), Indian Sign Language (ISL), or any complete natural sign language.

---

## 🚀 Key Features

- **100% Local & Offline**: Operates completely without internet, remote APIs, cloud servers, or external language models.
- **Modern Assistive Desktop UI**: Built with **PySide6 (Qt for Python)** featuring a professional Windows dark theme.
- **Multi-Hand Tracking**: Uses Google MediaPipe Hands (v0.10.21) supporting 1-hand and 2-hand gestures simultaneously (up to 42 landmarks, 131-dimensional feature vector).
- **Scale & Translation Invariant**: Landmarks are normalized relative to wrist origin and scaled by hand span, functioning accurately regardless of distance from camera.
- **Smart Debouncing & Hold-to-Add**: 12-frame majority voting eliminates noisy flicker. Holding a stable sign for ~0.8s automatically appends the word once.
- **Sentence Builder**: Build multi-word sentences (`HELLO HELP THANK YOU`), with full Undo, Clear, and Copy controls.
- **Zero-Latency Offline Speech**: Uses native Windows Speech API (`SAPI.SpVoice` with `pyttsx3` fallback) executed asynchronously without stuttering the video feed.
- **Live Diagnostics & Settings**: View real-time system status (Camera, MediaPipe, ML Model, Speech Engine) and customize confidence thresholds and hold durations.

---

## 🖐 Supported Signs (Current Prototype)

The current trained model (`gesture_model.joblib`) recognizes 5 static gestures with **99.5% accuracy**:

| Gesture | Configuration | Visual Description | Usage |
| :--- | :---: | :--- | :--- |
| **`HELLO`** | 1 Hand | Open palm facing camera, fingers extended upright | Greeting |
| **`YES`** | 1 Hand | Closed fist with thumb upright along fingers | Affirmation |
| **`NO`** | 1 Hand | Thumb, index, and middle finger tips pinched together | Negation |
| **`HELP`** | 2 Hands | Flat non-dominant hand supporting closed dominant fist on top | Assistance |
| **`THANK_YOU`** | 1 Hand | Flat open hand with fingers together, placed near chin/chest | Courtesy |

---

## 🏗️ Architecture & Pipeline

```text
       WEBCAM (720p HD @ 30 FPS)
                 ↓
    MEDIAPIPE HAND DETECTION (Up to 2 Hands)
                 ↓
   131D NORMALIZED LANDMARK EXTRACTION
     (Wrist-relative, scale invariant, inter-wrist delta)
                 ↓
       RANDOM FOREST CLASSIFIER (Local CPU inference <1ms)
                 ↓
     ANTI-JITTER DEBOUNCING & HOLD-TO-ADD (~0.8s)
                 ↓
          SENTENCE BUILDER (Dock)
                 ↓
     OFFLINE TEXT-TO-SPEECH (Windows SAPI / pyttsx3)
```

---

## 📂 Project Structure

```text
SignSync/
├── app.py                  # PySide6 desktop application entry point
├── predictor.py            # Landmark normalization & ML inference engine
├── speech.py               # Thread-safe offline speech synthesis
├── collect_data.py         # Standalone landmark dataset collection tool
├── train_model.py          # Standalone Random Forest training & evaluation script
├── requirements.txt        # Application dependencies
├── SignSync.spec           # Standalone PyInstaller Windows packaging specification
├── README.md               # Documentation
│
├── model/
│   └── gesture_model.joblib  # Trained Random Forest classifier (99.5% accuracy)
│
├── dataset/
│   ├── HELLO.csv           # 200 recorded samples
│   ├── HELP.csv            # 200 recorded samples
│   ├── NO.csv              # 200 recorded samples
│   ├── THANK_YOU.csv       # 200 recorded samples
│   └── YES.csv             # 200 recorded samples
│
├── assets/
│   ├── icon.png            # Application branding icon
│   └── logo.png            # Application logo
│
└── ui/
    ├── __init__.py
    ├── main_window.py      # Main window layout, HUD & action handlers
    ├── widgets.py          # Custom badges, meters & camera viewport
    ├── styles.py           # Windows-inspired dark theme QSS stylesheet
    ├── dialogs.py          # Supported Signs, How It Works, System Status, Settings, History
    └── camera_thread.py    # Dedicated QThread for camera I/O & MediaPipe processing
```

---

## ⚙️ Installation & Setup

### 1. Activate Virtual Environment
Open PowerShell inside `C:\Users\gagan\SignSync`:

```powershell
C:\Users\gagan\venv\Scripts\Activate.ps1
```

### 2. Verify Dependencies
Install/verify requirements:
```powershell
pip install -r requirements.txt
```

---

## 🎮 How to Run

Launch the desktop application:

```powershell
python app.py
```

### Command-Line Options:
```powershell
python app.py --fullscreen         # Launch directly into Fullscreen Mode
python app.py --camera 0           # Select specific webcam index (default: 0)
python app.py --threshold 0.75     # Set minimum confidence threshold (default: 75%)
```

---

## ⌨️ Keyboard Shortcuts

| Shortcut | Function |
| :--- | :--- |
| **`[SPACE]`** | Manually add currently recognized sign to sentence |
| **`Hold (~0.8s)`** | Automatically adds stable sign to sentence (once per hold) |
| **`[S]`** | **Speak aloud** using offline Text-to-Speech (speaks sentence or current sign) |
| **`[C]`** | Clear active sentence |
| **`[BACKSPACE]`** | Undo / remove last added word |
| **`[F]`** or **`[F11]`** | Toggle Fullscreen mode |
| **`[Q]`** or **`[ESC]`** | Cleanly exit application |

---

## 📦 Packaging as a Windows Executable (`SignSync.exe`)

To build a standalone Windows `.exe` using PyInstaller:

1. Install PyInstaller into your virtual environment:
   ```powershell
   pip install pyinstaller
   ```
2. Build using the included specification:
   ```powershell
   pyinstaller SignSync.spec
   ```
3. The standalone build will be generated in `dist/SignSync/SignSync.exe`.

> **MediaPipe Packaging Note**: The included `SignSync.spec` uses `collect_data_files('mediapipe')` to automatically bundle MediaPipe's C++ binary protobuf graphs (`.binarypb`) and models so the executable runs on any Windows machine without requiring Python.

---

## 🛠️ Retraining or Adding New Gestures

If you wish to add new signs or retrain:

1. **Collect Data**:
   ```powershell
   python collect_data.py --gesture CUSTOM_NAME --samples 200
   ```
2. **Train Classifier**:
   ```powershell
   python train_model.py
   ```
   *The new gesture will automatically appear in the desktop app and the Supported Signs dialog!*

---

## 🔮 Roadmap: Current Prototype vs. Future Extensions

| Feature | Current Prototype (Hackathon MVP) | Future Extension |
| :--- | :--- | :--- |
| **Gesture Type** | 5 Selected Static Hand Signs | Continuous Dynamic & Temporal Signs (LSTM/Transformer) |
| **Hands Tracked** | Up to 2 Hands (42 Landmarks) | Full Body Pose + Facial Expression (MediaPipe Holistic) |
| **Vocabulary** | 5 High-Impact Phrases (99.5% accuracy) | Full ASL / ISL Fingerspelling and Dictionary |
| **Speech Output** | Offline Windows Speech (SAPI / pyttsx3) | Multi-language Voice Synthesis & Neural Voice TTS |
| **Sentence Structure**| Word Aggregation (`HELLO HELP`) | Grammar Synthesizer & Contextual Natural Language Flow |

---

## 🔒 Privacy Statement

All video frames, hand landmark coordinates, and speech operations are performed **100% locally on your device's CPU**. No images, video streams, or user data are ever recorded to external servers or transmitted across a network.
