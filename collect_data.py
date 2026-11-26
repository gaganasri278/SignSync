"""
SignSync - Dataset Collector
Collects normalized hand landmark features (up to 2 hands) using MediaPipe
and saves them to individual CSV files in dataset/ for training.
"""

import os
import sys
import time
import argparse
from typing import List
import cv2
import mediapipe as mp
import pandas as pd
import numpy as np

from predictor import extract_landmarks, get_feature_names
from speech import speak

# Target gestures for SignSync
DEFAULT_GESTURES = [
    "HELLO",
    "YES",
    "NO",
    "HELP",
    "THANK_YOU"
]

DATASET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset")


def draw_hud(
    frame, gesture_name: str, collected: int, target: int,
    hand_count: int, state: str, countdown_sec: int = 0,
    session_id: str = "session_1", hand_type: str = "right"
):
    """Draws a professional, clean HUD for the data collection window."""
    h, w, _ = frame.shape

    # 1. Semi-transparent top bar
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 100), (20, 24, 30), -1)
    # Bottom controls bar
    cv2.rectangle(overlay, (0, h - 45), (w, h), (20, 24, 30), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    # 2. Title & Status
    cv2.putText(frame, "SignSync | Data Collection", (20, 32), cv2.FONT_HERSHEY_DUPLEX, 0.8, (0, 240, 255), 2)
    
    status_color = (0, 255, 120) if state == "RECORDING" else (0, 215, 255)
    hud_info = f"Gesture: {gesture_name} | {session_id} ({hand_type.upper()})"
    cv2.putText(frame, hud_info, (20, 68), cv2.FONT_HERSHEY_DUPLEX, 0.65, (255, 255, 255), 2)
    
    # Progress text
    progress_pct = int((collected / target) * 100) if target > 0 else 0
    prog_text = f"Samples: {collected}/{target} ({progress_pct}%)"
    cv2.putText(frame, prog_text, (w - 320, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    # Hand count badge
    hand_color = (0, 255, 120) if hand_count > 0 else (0, 0, 255)
    hand_text = f"Hands Detected: {hand_count}/2"
    cv2.putText(frame, hand_text, (w - 320, 68), cv2.FONT_HERSHEY_SIMPLEX, 0.6, hand_color, 2)

    # 3. Progress bar below top bar
    bar_x1, bar_y = 20, 85
    bar_w = w - 40
    bar_h = 8
    cv2.rectangle(frame, (bar_x1, bar_y), (bar_x1 + bar_w, bar_y + bar_h), (50, 50, 50), -1)
    fill_w = int(bar_w * (collected / target)) if target > 0 else 0
    if fill_w > 0:
        cv2.rectangle(frame, (bar_x1, bar_y), (bar_x1 + fill_w, bar_y + bar_h), (0, 255, 120), -1)

    # 4. Countdown overlay if in READY state
    if state == "COUNTDOWN" and countdown_sec > 0:
        center_x, center_y = w // 2, h // 2
        cv2.circle(frame, (center_x, center_y), 70, (20, 24, 30), -1)
        cv2.circle(frame, (center_x, center_y), 70, (0, 240, 255), 4)
        cd_str = str(countdown_sec)
        cv2.putText(frame, cd_str, (center_x - 22, center_y + 25), cv2.FONT_HERSHEY_DUPLEX, 2.5, (0, 240, 255), 4)
        cv2.putText(frame, f"Pose '{gesture_name}' ({hand_type})!", (center_x - 170, center_y + 120), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    elif state == "PAUSED":
        center_x, center_y = w // 2, h // 2
        cv2.putText(frame, "PAUSED - Press 'P' to Resume", (center_x - 210, center_y), cv2.FONT_HERSHEY_DUPLEX, 1.0, (0, 215, 255), 2)

    elif state == "RECORDING":
        if hand_type == "both" and hand_count < 2:
            cv2.putText(frame, "Please show BOTH hands (2/2) in view!", (w // 2 - 250, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 100, 255), 2)
        elif hand_count == 0:
            cv2.putText(frame, "Please place hand(s) in camera view!", (w // 2 - 230, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 100, 255), 2)

    # 5. Bottom controls
    controls = "[P] Pause/Resume    [SPACE] Force Record    [Q] Abort/Back"
    cv2.putText(frame, controls, (20, h - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (200, 200, 200), 1)


def save_samples(
    gesture_name: str,
    samples: List[np.ndarray],
    session_id: str = "session_1",
    hand_type: str = "right"
) -> str:
    """Saves collected feature rows to CSV in dataset/ with session and hand metadata."""
    os.makedirs(DATASET_DIR, exist_ok=True)
    csv_file = os.path.join(DATASET_DIR, f"{gesture_name}.csv")

    feature_cols = get_feature_names()
    columns = feature_cols + ["label", "session_id", "hand_type"]

    rows = []
    for sample in samples:
        row = list(sample) + [gesture_name, session_id, hand_type]
        rows.append(row)

    df_new = pd.DataFrame(rows, columns=columns)

    if os.path.exists(csv_file):
        # Append to existing with column harmonization
        df_existing = pd.read_csv(csv_file)
        if "session_id" not in df_existing.columns:
            df_existing["session_id"] = "session_0"
        if "hand_type" not in df_existing.columns:
            df_existing["hand_type"] = "both" if gesture_name == "HELP" else "right"
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        df_combined.to_csv(csv_file, index=False)
        total_samples = len(df_combined)
        print(f"\n[Dataset] Appended {len(samples)} samples to {csv_file}. (Total in file: {total_samples})")
    else:
        df_new.to_csv(csv_file, index=False)
        print(f"\n[Dataset] Saved {len(samples)} samples to {csv_file}")

    return csv_file


def collect_gesture(
    gesture_name: str,
    target_samples: int = 150,
    camera_id: int = 0,
    session_id: str = "session_1",
    hand_type: str = "right"
) -> bool:
    """
    Main loop to collect landmark data for a specific gesture and session.
    """
    print(f"\n" + "=" * 60)
    print(f" Starting data collection for gesture: {gesture_name}")
    print(f" Session ID: {session_id} | Target Hand: {hand_type}")
    print(f" Target sample count: {target_samples}")
    print("=" * 60)

    cap = cv2.VideoCapture(camera_id)
    if not cap.isOpened():
        print(f"[Error] Could not open camera {camera_id}.")
        return False

    # MediaPipe Hands
    mp_hands = mp.solutions.hands
    mp_draw = mp.solutions.drawing_utils
    mp_draw_styles = mp.solutions.drawing_styles

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=2,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )

    collected_samples: List[np.ndarray] = []
    
    # State tracking
    state = "COUNTDOWN"
    countdown_start = time.time()
    countdown_duration = 3.5  # 3 seconds to get ready

    last_sample_time = 0
    sample_interval = 0.035  # ~30 samples per sec for diverse micro-movements
    
    speak(f"Prepare gesture: {gesture_name.replace('_', ' ')}")

    try:
        while len(collected_samples) < target_samples:
            success, frame = cap.read()
            if not success:
                print("[Error] Failed to read frame from camera.")
                break

            # Mirror view for intuitive user experience
            frame = cv2.flip(frame, 1)

            # Process with MediaPipe
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            # Draw hand landmarks
            if results.multi_hand_landmarks:
                for hand_landmarks in results.multi_hand_landmarks:
                    mp_draw.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS,
                        mp_draw_styles.get_default_hand_landmarks_style(),
                        mp_draw_styles.get_default_hand_connections_style()
                    )

            # Extract features (131 dims, normalized)
            features, has_hands, hand_count = extract_landmarks(results)

            current_time = time.time()
            countdown_left = max(0, int(countdown_duration - (current_time - countdown_start)) + 1)

            # Manage state transitions
            if state == "COUNTDOWN":
                if current_time - countdown_start >= countdown_duration:
                    state = "RECORDING"
            elif state == "RECORDING":
                valid_hands = (hand_count >= 2) if hand_type == "both" else has_hands
                if valid_hands and (current_time - last_sample_time >= sample_interval):
                    collected_samples.append(features)
                    last_sample_time = current_time

            # Draw HUD
            draw_hud(
                frame,
                gesture_name=gesture_name,
                collected=len(collected_samples),
                target=target_samples,
                hand_count=hand_count,
                state=state,
                countdown_sec=countdown_left if state == "COUNTDOWN" else 0,
                session_id=session_id,
                hand_type=hand_type
            )

            cv2.imshow("SignSync - Dataset Collector", frame)
            key = cv2.waitKey(1) & 0xFF

            # Key controls
            if key == ord("q"):
                print("\nCollection aborted by user.")
                break
            elif key == ord("p"):
                if state == "RECORDING":
                    state = "PAUSED"
                elif state == "PAUSED":
                    state = "RECORDING"
            elif key == 32:  # SPACE key
                if state == "COUNTDOWN":
                    state = "RECORDING"
                elif has_hands:
                    collected_samples.append(features)

        # Check if collection completed
        if len(collected_samples) >= target_samples:
            # Show completed overlay for 1 second
            overlay = frame.copy()
            cv2.rectangle(overlay, (0, 0), (frame.shape[1], frame.shape[0]), (0, 0, 0), -1)
            cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)
            cv2.putText(frame, "COLLECTION COMPLETE!", (frame.shape[1] // 2 - 250, frame.shape[0] // 2),
                        cv2.FONT_HERSHEY_DUPLEX, 1.2, (0, 255, 120), 3)
            cv2.imshow("SignSync - Dataset Collector", frame)
            cv2.waitKey(1000)

            save_samples(gesture_name, collected_samples, session_id=session_id, hand_type=hand_type)
            speak(f"{gesture_name.replace('_', ' ')} recorded successfully.")
            return True
        else:
            if collected_samples:
                print(f"Saving partial collection of {len(collected_samples)} samples...")
                save_samples(gesture_name, collected_samples, session_id=session_id, hand_type=hand_type)
            return False

    finally:
        cap.release()
        hands.close()
        cv2.destroyAllWindows()


def show_menu():
    """Interactive command-line menu for data collection with session support."""
    while True:
        print("\n" + "=" * 58)
        print("          SignSync - Multi-Session Gesture Collector         ")
        print("=" * 58)
        print("Target Gestures:")
        for idx, g in enumerate(DEFAULT_GESTURES, 1):
            csv_path = os.path.join(DATASET_DIR, f"{g}.csv")
            sample_count = 0
            session_count = 0
            if os.path.exists(csv_path):
                try:
                    df = pd.read_csv(csv_path)
                    sample_count = len(df)
                    if "session_id" in df.columns:
                        session_count = df["session_id"].nunique()
                    else:
                        session_count = 1
                except Exception:
                    pass
            status = f"({sample_count} samples across {session_count} session{'s' if session_count != 1 else ''})" if sample_count > 0 else "(no data)"
            print(f"  [{idx}] {g:<12} {status}")

        print("  [6] Enter Custom Gesture Name")
        print("  [Q] Finish and Exit to Training")
        print("-" * 58)

        choice = input("Select an option (1-6 or Q): ").strip()
        if choice.lower() == "q":
            print("\nExiting collection menu.")
            print("Next step: Run 'python train_model.py' to evaluate or train your model!")
            break

        selected_gesture = None
        if choice in ["1", "2", "3", "4", "5"]:
            selected_gesture = DEFAULT_GESTURES[int(choice) - 1]
        elif choice == "6":
            custom_name = input("Enter custom gesture label (e.g., PEACE, STOP): ").strip().upper()
            if custom_name:
                selected_gesture = custom_name.replace(" ", "_")
        else:
            print("Invalid selection. Please choose 1-6 or Q.")
            continue

        if not selected_gesture:
            continue

        # Session ID prompt
        default_sess = f"session_{time.strftime('%m%d_%H%M')}"
        session_input = input(f"Enter session name [default: {default_sess}]: ").strip()
        session_id = session_input if session_input else default_sess

        # Hand prompt
        default_hand = "both" if selected_gesture == "HELP" else "right"
        hand_input = input(f"Target hand (right / left / both) [default: {default_hand}]: ").strip().lower()
        hand_type = hand_input if hand_input in ["left", "right", "both"] else default_hand

        # Sample count prompt
        samples_input = input(f"Enter target sample count (recommended: 150) [150]: ").strip()
        target_count = 150
        if samples_input.isdigit() and int(samples_input) > 0:
            target_count = int(samples_input)

        collect_gesture(
            selected_gesture,
            target_samples=target_count,
            session_id=session_id,
            hand_type=hand_type
        )


def main():
    parser = argparse.ArgumentParser(description="Collect hand gesture landmark data for SignSync")
    parser.add_argument("--gesture", type=str, help="Gesture label to collect (e.g. HELLO, YES, HELP)")
    parser.add_argument("--samples", type=int, default=150, help="Number of samples to collect (default: 150)")
    parser.add_argument("--camera", type=int, default=0, help="Webcam device index (default: 0)")
    parser.add_argument("--session", type=str, default=None, help="Session identifier (e.g. session_1, session_2)")
    parser.add_argument("--hand", type=str, default="right", choices=["right", "left", "both"], help="Target hand (right, left, both)")
    args = parser.parse_args()

    if args.gesture:
        gesture_name = args.gesture.strip().upper().replace(" ", "_")
        session_id = args.session if args.session else f"session_{time.strftime('%m%d_%H%M')}"
        hand_type = "both" if gesture_name == "HELP" else args.hand
        collect_gesture(
            gesture_name,
            target_samples=args.samples,
            camera_id=args.camera,
            session_id=session_id,
            hand_type=hand_type
        )
    else:
        show_menu()


if __name__ == "__main__":
    main()
