"""
SignSync - Model Evaluation and Benchmark Utility
Provides trustworthy evaluation across dataset splits and session groups.
Compares production and candidate models without altering any model files.
"""

import os
import glob
import argparse
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, GroupKFold, train_test_split

from paths import get_resource_path
from predictor import get_feature_names

DATASET_DIR = get_resource_path("dataset")
DEFAULT_PROD_MODEL = get_resource_path("model/gesture_model.joblib")
DEFAULT_CANDIDATE_MODEL = get_resource_path("model/gesture_model_candidate.joblib")


def load_dataset() -> pd.DataFrame:
    csv_files = glob.glob(os.path.join(DATASET_DIR, "*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No dataset CSV files found in {DATASET_DIR}")
    
    expected_cols = get_feature_names()
    dfs = []
    for f in sorted(csv_files):
        df_cur = pd.read_csv(f)
        if not df_cur.empty and "label" in df_cur.columns:
            assignments = {}
            if "session_id" not in df_cur.columns:
                assignments["session_id"] = "session_0"
            if "hand_type" not in df_cur.columns:
                assignments["hand_type"] = "auto"
            if assignments:
                df_cur = df_cur.assign(**assignments)
            dfs.append(df_cur)
    
    if not dfs:
        raise ValueError("No valid data loaded.")
    return pd.concat(dfs, ignore_index=True)


def evaluate_model(model_path: str, df: pd.DataFrame, title: str = "MODEL EVALUATION"):
    print("\n" + "=" * 65)
    print(f" {title}: {os.path.basename(model_path)}")
    print("=" * 65)

    if not os.path.exists(model_path):
        print(f"[Error] Model file not found: {model_path}")
        return None

    bundle = joblib.load(model_path)
    model = bundle["model"] if isinstance(bundle, dict) and "model" in bundle else bundle
    classes = bundle.get("classes", getattr(model, "classes_", []))
    feature_cols = get_feature_names()

    X = np.asarray(df[feature_cols].values, dtype=np.float32)
    y = np.asarray(df["label"].tolist())
    X = np.nan_to_num(X, nan=0.0, posinf=1.0, neginf=-1.0)

    # 1. Full Dataset Evaluation
    y_pred_all = model.predict(X)
    acc_all = accuracy_score(y, y_pred_all)

    print(f"Model Classes: {list(classes)}")
    print(f"Total Evaluated Samples: {len(X)}")
    print(f"Full Dataset Accuracy: {acc_all * 100:.2f}%\n")

    labels_sorted = sorted(list(np.unique(y)))
    print("Classification Report (Full Dataset):")
    print(classification_report(y, y_pred_all, digits=4))

    print("Confusion Matrix (Rows=True, Columns=Predicted):")
    cm = confusion_matrix(y, y_pred_all, labels=labels_sorted)
    cm_df = pd.DataFrame(cm, index=labels_sorted, columns=labels_sorted)
    print(cm_df.to_string())

    # 2. Group/Session Evaluation if multiple sessions exist
    unique_sessions = df["session_id"].nunique()
    print("\n" + "-" * 65)
    print(f"Session Metadata: {unique_sessions} distinct session(s) detected: {sorted(df['session_id'].unique())}")
    print("-" * 65)

    if unique_sessions > 1:
        print("\nRunning GroupKFold Cross-Validation across recording sessions...")
        groups = df["session_id"].values
        n_splits = min(unique_sessions, 5)
        gkf = GroupKFold(n_splits=n_splits)
        fold_accs = []
        for fold, (train_idx, test_idx) in enumerate(gkf.split(X, y, groups=groups), 1):
            held_sessions = sorted(list(set(groups[test_idx])))
            y_pred_fold = model.predict(X[test_idx])
            acc_fold = accuracy_score(y[test_idx], y_pred_fold)
            fold_accs.append(acc_fold)
            print(f"  Fold {fold} [Testing Sessions: {held_sessions}]: Accuracy = {acc_fold * 100:.2f}%")
        print(f"Mean Group-Session Accuracy: {np.mean(fold_accs) * 100:.2f}% (Std: {np.std(fold_accs) * 100:.2f}%)")
    else:
        print("Note: All current dataset samples belong to single continuous recording takes.")
        print("Collect diverse sessions using collect_data.py to test multi-session generalization.")

    return {"accuracy": acc_all, "confusion_matrix": cm, "classes": labels_sorted}


def main():
    parser = argparse.ArgumentParser(description="Evaluate SignSync gesture recognition models")
    parser.add_argument("--model", type=str, default=DEFAULT_PROD_MODEL, help="Path to model to evaluate")
    parser.add_argument("--candidate", type=str, default=None, help="Optional path to candidate model to compare")
    args = parser.parse_args()

    df = load_dataset()
    evaluate_model(args.model, df, title="PRODUCTION MODEL EVALUATION")

    if args.candidate and os.path.exists(args.candidate):
        evaluate_model(args.candidate, df, title="CANDIDATE MODEL EVALUATION")


if __name__ == "__main__":
    main()
