"""
SignSync - Model Trainer
Loads all collected gesture CSV files from dataset/, trains a RandomForestClassifier,
evaluates performance (accuracy, classification report, confusion matrix),
and exports the model using joblib to model/gesture_model.joblib.
"""

import os
import glob
import time
import argparse
from typing import List, Tuple, Dict, Any, Optional
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GroupKFold
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import joblib

from predictor import get_feature_names

DATASET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dataset")
MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")
MODEL_PATH = os.path.join(MODEL_DIR, "gesture_model.joblib")
CANDIDATE_MODEL_PATH = os.path.join(MODEL_DIR, "gesture_model_candidate.joblib")


def load_dataset(dataset_dir: str = DATASET_DIR) -> Tuple[pd.DataFrame, List[str]]:
    """
    Scans dataset_dir for all CSV files, validates columns, and returns a unified DataFrame.
    """
    if not os.path.exists(dataset_dir):
        raise FileNotFoundError(f"Dataset directory '{dataset_dir}' does not exist.")

    csv_files = glob.glob(os.path.join(dataset_dir, "*.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in '{dataset_dir}'.\n"
            f"Please collect training data first by running:\n"
            f"  python collect_data.py"
        )

    expected_features = get_feature_names()
    required_cols = set(expected_features + ["label"])

    dfs = []
    print("\n" + "=" * 60)
    print(f" Loading gesture datasets from: {dataset_dir}")
    print("=" * 60)

    for f in csv_files:
        filename = os.path.basename(f)
        try:
            df_cur = pd.read_csv(f)
            # Check for empty files
            if df_cur.empty:
                print(f"  [Skipped] {filename:<20} (Empty file)")
                continue

            # Check if required columns exist
            missing_cols = required_cols - set(df_cur.columns)
            if missing_cols:
                print(f"  [Skipped] {filename:<20} (Missing {len(missing_cols)} columns)")
                continue

            # Ensure label column is string
            df_cur["label"] = df_cur["label"].astype(str)
            dfs.append(df_cur)
            print(f"  [Loaded]  {filename:<20} ({len(df_cur)} samples)")
        except Exception as e:
            print(f"  [Error]   {filename:<20} Failed to read: {e}")

    if not dfs:
        raise ValueError(
            "No valid CSV datasets could be loaded from dataset/.\n"
            "Please record gestures using: python collect_data.py"
        )

    full_df = pd.concat(dfs, ignore_index=True)
    return full_df, expected_features


def train(
    test_size: float = 0.2,
    random_state: int = 42,
    n_estimators: int = 100,
    output_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Trains and evaluates the RandomForest classifier.
    """
    if output_path is None:
        output_path = CANDIDATE_MODEL_PATH
    # 1. Load data
    try:
        df, feature_cols = load_dataset()
    except (FileNotFoundError, ValueError) as err:
        print(f"\n[Error] {err}")
        return {}

    # 2. Check class balance and count
    class_counts = df["label"].value_counts()
    unique_classes = list(class_counts.index)
    total_samples = len(df)

    print("\n" + "-" * 60)
    print(f" Dataset Summary: {total_samples} total samples across {len(unique_classes)} classes")
    print("-" * 60)
    for c, cnt in class_counts.items():
        pct = (cnt / total_samples) * 100
        print(f"  - {c:<15}: {cnt:>5} samples ({pct:>5.1f}%)")

    if len(unique_classes) < 2:
        print("\n[Error] At least 2 distinct gesture classes are required to train a classifier.")
        print(f"Found classes: {unique_classes}")
        print("Please run 'python collect_data.py' to record another gesture.")
        return {}

    # Check for minimal samples
    min_count = class_counts.min()
    if min_count < 10:
        print(f"\n[Warning] Some classes have very few samples (minimum is {min_count}).")
        print("For optimal accuracy, collect at least 100-200 samples per gesture.")

    # 3. Prepare X and y
    X = np.asarray(df[feature_cols].values, dtype=np.float32)
    y = np.asarray(df["label"].tolist())

    # Replace any NaNs with 0.0
    X = np.nan_to_num(X, nan=0.0, posinf=1.0, neginf=-1.0)

    # 4. Train/Test Split
    try:
        X_train, X_test, y_train, y_test = train_test_split(
            X, y,
            test_size=test_size,
            random_state=random_state,
            stratify=y
        )
    except Exception as e:
        print(f"[Warning] Stratified split failed ({e}), falling back to non-stratified split.")
        X_train, X_test, y_train, y_test = train_test_split(
            X, y,
            test_size=test_size,
            random_state=random_state
        )

    print(f"\nTraining set: {len(X_train)} samples | Testing set: {len(X_test)} samples")

    # 5. Train Random Forest Classifier
    print(f"\nTraining RandomForestClassifier (n_estimators={n_estimators}, max_depth=16)...")
    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=16,
        min_samples_split=2,
        min_samples_leaf=1,
        random_state=random_state,
        n_jobs=-1
    )

    start_time = time.time()
    clf.fit(X_train, y_train)
    train_time = time.time() - start_time
    print(f"Training completed in {train_time:.2f} seconds.")

    # 6. Evaluation
    y_pred = clf.predict(X_test)
    accuracy = accuracy_score(y_test, y_pred)

    print("\n" + "=" * 60)
    print(f"                  EVALUATION RESULTS                  ")
    print("=" * 60)
    print(f" Overall Accuracy: {accuracy * 100:.2f}%")
    print("-" * 60)
    print("Classification Report:")
    print(classification_report(y_test, y_pred, digits=4))

    print("Confusion Matrix:")
    labels_sorted = sorted(unique_classes)
    cm = confusion_matrix(y_test, y_pred, labels=labels_sorted)
    cm_df = pd.DataFrame(cm, index=labels_sorted, columns=labels_sorted)
    print(cm_df.to_string())
    print("=" * 60)

    # Multi-session cross validation if session_id is available
    if "session_id" in df.columns and df["session_id"].nunique() > 1:
        print("\n" + "-" * 60)
        print(" Multi-Session Cross-Validation (GroupKFold):")
        print("-" * 60)
        groups = df["session_id"].values
        n_splits = min(df["session_id"].nunique(), 5)
        gkf = GroupKFold(n_splits=n_splits)
        fold_scores = []
        for f_idx, (tr_idx, val_idx) in enumerate(gkf.split(X, y, groups=groups), 1):
            clf_fold = RandomForestClassifier(
                n_estimators=n_estimators, max_depth=16, min_samples_split=2,
                min_samples_leaf=1, random_state=random_state, n_jobs=-1
            )
            clf_fold.fit(X[tr_idx], y[tr_idx])
            pred_fold = clf_fold.predict(X[val_idx])
            score_fold = accuracy_score(y[val_idx], pred_fold)
            fold_scores.append(score_fold)
            val_sessions = sorted(list(set(groups[val_idx])))
            print(f"  Fold {f_idx} [Val Sessions: {val_sessions}]: Accuracy = {score_fold * 100:.2f}%")
        print(f"  Mean Cross-Session Accuracy: {np.mean(fold_scores) * 100:.2f}% (Std: {np.std(fold_scores) * 100:.2f}%)")

    # 7. Save model with metadata
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    bundle = {
        "model": clf,
        "classes": list(clf.classes_),
        "feature_names": feature_cols,
        "accuracy": float(accuracy),
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "class_counts": class_counts.to_dict(),
        "total_samples": total_samples
    }

    joblib.dump(bundle, output_path)
    print(f"\n[Success] Model saved successfully to:")
    print(f"  {os.path.abspath(output_path)}")
    if os.path.abspath(output_path) == os.path.abspath(MODEL_PATH):
        print("  [Notice] Production model was updated.")
    else:
        print("  [Notice] Saved as candidate model to protect production model.")
        print(f"  Compare models using: python eval_model.py --model model/gesture_model.joblib --candidate {output_path}")

    return bundle


def main():
    parser = argparse.ArgumentParser(description="Train SignSync gesture recognition model")
    parser.add_argument("--test-size", type=float, default=0.2, help="Test set split ratio (default: 0.2)")
    parser.add_argument("--trees", type=int, default=100, help="Number of trees in Random Forest (default: 100)")
    parser.add_argument("--output", type=str, default=CANDIDATE_MODEL_PATH, help="Output path for model bundle (default: candidate model)")
    parser.add_argument("--overwrite-prod", action="store_true", help="Explicitly allow saving directly to production model/gesture_model.joblib")
    args = parser.parse_args()

    target_output = MODEL_PATH if args.overwrite_prod else args.output
    train(test_size=args.test_size, n_estimators=args.trees, output_path=target_output)


if __name__ == "__main__":
    main()
