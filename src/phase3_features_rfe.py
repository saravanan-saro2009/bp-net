"""
Phase 3: Feature Engineering, Train/Test Split, Scaling, and RFE
Project: BP-Net - Blood Pressure Prediction

IMPORTANT RULES FOLLOWED:
- Never use ap_hi, ap_lo, or cardio as input features.
- Split train/test BEFORE scaling or feature selection (no data leakage).
"""

import os
import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.feature_selection import RFE
from sklearn.linear_model import LinearRegression

sns.set_theme(style="whitegrid")

CLEANED_PATH = "data/cardio_cleaned.csv"
CHART_DIR = "outputs/charts"
MODEL_DIR = "models"
os.makedirs(CHART_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)

# 1. Load cleaned data
df = pd.read_csv(CLEANED_PATH)

# 2. Define input features (STRICTLY excluding ap_hi, ap_lo, cardio, and raw age in days)
FEATURE_COLS = [
    "age_years",
    "gender",
    "height",
    "weight",
    "bmi",
    "cholesterol",
    "gluc",
    "smoke",
    "alco",
    "active",
]

X = df[FEATURE_COLS].copy()
y_sys = df["ap_hi"].copy()          # Target 1: Systolic BP
y_dia = df["ap_lo"].copy()          # Target 2: Diastolic BP
y_hyp = df["hypertension"].copy()   # Target 3: Hypertension (0/1)

print("=== 1. FEATURES & TARGETS ===")
print(f"Input features ({len(FEATURE_COLS)}): {FEATURE_COLS}")
print("Excluded leaky columns: ['ap_hi', 'ap_lo', 'cardio']")

# 3. Split train/test FIRST (80% train, 20% test)
# Stratify on hypertension so both splits have the same class balance
X_train, X_test, y_sys_train, y_sys_test, y_dia_train, y_dia_test, y_hyp_train, y_hyp_test = (
    train_test_split(
        X, y_sys, y_dia, y_hyp,
        test_size=0.2,
        random_state=42,
        stratify=y_hyp,
    )
)

print("\n=== 2. TRAIN / TEST SPLIT ===")
print(f"Training set: {len(X_train):,} rows (80%)")
print(f"Testing set:  {len(X_test):,} rows (20%)")

# 4. Fit StandardScaler ONLY on training data
scaler = StandardScaler()
X_train_scaled = pd.DataFrame(
    scaler.fit_transform(X_train), columns=FEATURE_COLS, index=X_train.index
)
X_test_scaled = pd.DataFrame(
    scaler.transform(X_test), columns=FEATURE_COLS, index=X_test.index
)
print("StandardScaler fitted on X_train ONLY and applied to both sets.")

# 5. Run RFE (Recursive Feature Elimination) on TRAINING data only
# Select top 8 features out of 10 using LinearRegression
N_SELECT = 8
print(f"\n=== 3. RFE FEATURE SELECTION (Top {N_SELECT} of {len(FEATURE_COLS)}) ===")

rfe_sys = RFE(estimator=LinearRegression(), n_features_to_select=N_SELECT)
rfe_sys.fit(X_train_scaled, y_sys_train)

rfe_dia = RFE(estimator=LinearRegression(), n_features_to_select=N_SELECT)
rfe_dia.fit(X_train_scaled, y_dia_train)

rfe_table = pd.DataFrame({
    "Feature": FEATURE_COLS,
    "Sys_Rank": rfe_sys.ranking_,
    "Sys_Selected": rfe_sys.support_,
    "Dia_Rank": rfe_dia.ranking_,
    "Dia_Selected": rfe_dia.support_,
}).sort_values("Sys_Rank")

print(rfe_table.to_string(index=False))

# Use the union of selected features (all strong predictors for either BP target)
selected_features = rfe_table[rfe_table["Sys_Selected"] | rfe_table["Dia_Selected"]]["Feature"].tolist()
# Keep original order
selected_features = [f for f in FEATURE_COLS if f in selected_features]
print(f"\nFinal selected features ({len(selected_features)}): {selected_features}")

# 6. Plot RFE Ranking Chart
fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
rfe_sys_sorted = rfe_table.sort_values("Sys_Rank")
sns.barplot(x="Sys_Rank", y="Feature", data=rfe_sys_sorted, color="#2b6cb0", ax=axes[0])
axes[0].set_title("RFE Ranking — Systolic BP (ap_hi)\n(Rank 1 = Selected / Most Important)")
axes[0].set_xlabel("RFE Rank (lower is better)")

rfe_dia_sorted = rfe_table.sort_values("Dia_Rank")
sns.barplot(x="Dia_Rank", y="Feature", data=rfe_dia_sorted, color="#2f855a", ax=axes[1])
axes[1].set_title("RFE Ranking — Diastolic BP (ap_lo)\n(Rank 1 = Selected / Most Important)")
axes[1].set_xlabel("RFE Rank (lower is better)")

plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "rfe_feature_ranking.png"), dpi=150)
plt.close()

# 7. Save split data, scaler, and selected features for Phases 4, 5, 6
bundle = {
    "all_features": FEATURE_COLS,
    "selected_features": selected_features,
    "X_train": X_train,
    "X_test": X_test,
    "y_sys_train": y_sys_train,
    "y_sys_test": y_sys_test,
    "y_dia_train": y_dia_train,
    "y_dia_test": y_dia_test,
    "y_hyp_train": y_hyp_train,
    "y_hyp_test": y_hyp_test,
}
joblib.dump(bundle, os.path.join(MODEL_DIR, "split_data.joblib"))
joblib.dump(scaler, os.path.join(MODEL_DIR, "scaler_all.joblib"))

print("\nSaved:")
print("  - models/split_data.joblib")
print("  - models/scaler_all.joblib")
print("  - outputs/charts/rfe_feature_ranking.png")
