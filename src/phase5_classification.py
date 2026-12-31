"""
Phase 5: Hypertension Classification (with SMOTE on TRAINING data ONLY)
Project: BP-Net - Blood Pressure Prediction

Rule:
- Hypertension = 1 if systolic (ap_hi) >= 140 OR diastolic (ap_lo) >= 90
- Apply SMOTE ONLY on training data, ONLY for classification.
- Report real test-set Accuracy, Precision, Recall, F1, and Confusion Matrix.
"""

import os
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from imblearn.over_sampling import SMOTE
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
)
from xgboost import XGBClassifier

sns.set_theme(style="whitegrid")

MODEL_DIR = "models"
OUTPUT_DIR = "outputs"
CHART_DIR = "outputs/charts"
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(CHART_DIR, exist_ok=True)

# 1. Load split data and scaler
bundle = joblib.load(os.path.join(MODEL_DIR, "split_data.joblib"))
scaler = joblib.load(os.path.join(MODEL_DIR, "scaler_selected.joblib"))
features = bundle["selected_features"]

X_train = bundle["X_train"][features].copy()
X_test = bundle["X_test"][features].copy()
y_train = bundle["y_hyp_train"]
y_test = bundle["y_hyp_test"]

# Scale for linear / MLP models
X_train_scaled = scaler.transform(X_train)
X_test_scaled = scaler.transform(X_test)

# 2. Apply SMOTE ONLY on training data
print("=== 1. APPLYING SMOTE ON TRAINING DATA ONLY ===")
print(f"Before SMOTE (train): Normal={(y_train==0).sum():,}, Hypertension={(y_train==1).sum():,}")

smote = SMOTE(random_state=42)
X_train_sm, y_train_sm = smote.fit_resample(X_train, y_train)
X_train_sm_scaled, y_train_sm_scaled = smote.fit_resample(X_train_scaled, y_train)

print(f"After  SMOTE (train): Normal={(y_train_sm==0).sum():,}, Hypertension={(y_train_sm==1).sum():,}")
print(f"Test set untouched:   Normal={(y_test==0).sum():,}, Hypertension={(y_test==1).sum():,}")

# 3. Define classifiers
models = {
    "Logistic Regression": (
        LogisticRegression(max_iter=500, random_state=42),
        True,
    ),
    "Random Forest": (
        RandomForestClassifier(
            n_estimators=100, max_depth=10, random_state=42, n_jobs=-1
        ),
        False,
    ),
    "XGBoost": (
        XGBClassifier(
            n_estimators=100, max_depth=5, learning_rate=0.05,
            eval_metric="logloss", random_state=42, n_jobs=-1
        ),
        False,
    ),
    "ANN (MLP)": (
        MLPClassifier(
            hidden_layer_sizes=(64, 32), max_iter=50,
            early_stopping=True, random_state=42
        ),
        True,
    ),
}

# 4. Train and evaluate on untouched test set
print("\n=== 2. HYPERTENSION CLASSIFICATION RESULTS (TEST SET) ===")
results = []
conf_matrices = {}
trained_models = {}

for name, (model, use_scaled) in models.items():
    Xtr = X_train_sm_scaled if use_scaled else X_train_sm
    ytr = y_train_sm_scaled if use_scaled else y_train_sm
    Xte = X_test_scaled if use_scaled else X_test

    model.fit(Xtr, ytr)
    preds = model.predict(Xte)

    acc = accuracy_score(y_test, preds)
    prec = precision_score(y_test, preds, zero_division=0)
    rec = recall_score(y_test, preds, zero_division=0)
    f1 = f1_score(y_test, preds, zero_division=0)
    cm = confusion_matrix(y_test, preds)

    print(f"  {name:20s} | Acc: {acc:.4f} | Prec: {prec:.4f} | Rec: {rec:.4f} | F1: {f1:.4f}")
    results.append({
        "Model": name,
        "Accuracy": round(float(acc), 4),
        "Precision": round(float(prec), 4),
        "Recall": round(float(rec), 4),
        "F1": round(float(f1), 4),
    })
    conf_matrices[name] = cm
    trained_models[name] = (model, use_scaled)

# 5. Save results table
results_df = pd.DataFrame(results)
results_csv = os.path.join(OUTPUT_DIR, "classification_results.csv")
results_df.to_csv(results_csv, index=False)
print(f"\nSaved classification metrics to: {results_csv}")

# 6. Pick and save the best classifier (highest F1 score)
best_row = results_df.loc[results_df["F1"].idxmax()]
best_name = best_row["Model"]
best_model, best_scaled = trained_models[best_name]
joblib.dump(
    {"name": best_name, "model": best_model, "scaled": best_scaled},
    os.path.join(MODEL_DIR, "best_classifier.joblib"),
)
print(f"Best classifier: {best_name} (F1={best_row['F1']}, Acc={best_row['Accuracy']})")

# 7. Plot Confusion Matrices (2x2 grid)
fig, axes = plt.subplots(2, 2, figsize=(10, 8))
for ax, (name, cm) in zip(axes.ravel(), conf_matrices.items()):
    sns.heatmap(
        cm, annot=True, fmt="d", cmap="Blues", cbar=False, ax=ax,
        xticklabels=["Normal", "Hypertension"],
        yticklabels=["Normal", "Hypertension"],
    )
    ax.set_title(f"{name}")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")

plt.suptitle("Hypertension Confusion Matrices (Test Set)", fontsize=14, fontweight="bold")
plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "confusion_matrices.png"), dpi=150)
plt.close()
print("Saved chart: outputs/charts/confusion_matrices.png")
