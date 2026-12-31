"""
Phase 4: Regression Models (Systolic & Diastolic Blood Pressure)
Project: BP-Net - Blood Pressure Prediction

Models compared:
1. Linear Regression (baseline)
2. Random Forest Regressor
3. XGBoost Regressor
4. ANN (scikit-learn MLPRegressor)

Metrics reported (real test-set numbers):
- MAE (Mean Absolute Error, in mmHg)
- RMSE (Root Mean Squared Error, in mmHg)
"""

import os
import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from xgboost import XGBRegressor

sns.set_theme(style="whitegrid")

MODEL_DIR = "models"
OUTPUT_DIR = "outputs"
CHART_DIR = "outputs/charts"
os.makedirs(MODEL_DIR, exist_ok=True)
os.makedirs(CHART_DIR, exist_ok=True)

# 1. Load the exact train/test split saved in Phase 3 (no data leakage)
bundle = joblib.load(os.path.join(MODEL_DIR, "split_data.joblib"))
features = bundle["selected_features"]

X_train = bundle["X_train"][features].copy()
X_test = bundle["X_test"][features].copy()
y_sys_train = bundle["y_sys_train"]
y_sys_test = bundle["y_sys_test"]
y_dia_train = bundle["y_dia_train"]
y_dia_test = bundle["y_dia_test"]

# 2. Fit a StandardScaler ONLY on training data for the selected 8 features
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)
joblib.dump(scaler, os.path.join(MODEL_DIR, "scaler_selected.joblib"))

# 3. Helper to build fresh models for each target
def get_models():
    return {
        "Linear Regression": (
            LinearRegression(),
            True,   # needs scaled input
        ),
        "Random Forest": (
            RandomForestRegressor(
                n_estimators=100, max_depth=10, random_state=42, n_jobs=-1
            ),
            False,
        ),
        "XGBoost": (
            XGBRegressor(
                n_estimators=100, max_depth=5, learning_rate=0.05,
                random_state=42, n_jobs=-1, verbosity=0
            ),
            False,
        ),
        "ANN (MLP)": (
            MLPRegressor(
                hidden_layer_sizes=(64, 32), max_iter=50,
                early_stopping=True, random_state=42
            ),
            True,   # needs scaled input
        ),
    }

# 4. Train and evaluate on BOTH targets
results = []
saved_models = {"systolic": {}, "diastolic": {}}

for target_name, y_tr, y_te in [
    ("systolic", y_sys_train, y_sys_test),
    ("diastolic", y_dia_train, y_dia_test),
]:
    print(f"\n=== TRAINING REGRESSION MODELS: {target_name.upper()} BP ===")
    for name, (model, use_scaled) in get_models().items():
        Xtr = X_train_scaled if use_scaled else X_train
        Xte = X_test_scaled if use_scaled else X_test

        model.fit(Xtr, y_tr)
        preds = model.predict(Xte)

        mae = mean_absolute_error(y_te, preds)
        rmse = root_mean_squared_error(y_te, preds)

        print(f"  {name:18s} | MAE: {mae:.3f} mmHg | RMSE: {rmse:.3f} mmHg")
        results.append({
            "Target": target_name.capitalize(),
            "Model": name,
            "MAE": round(float(mae), 3),
            "RMSE": round(float(rmse), 3),
        })
        saved_models[target_name][name] = (model, use_scaled)

# 5. Save results table
results_df = pd.DataFrame(results)
results_csv = os.path.join(OUTPUT_DIR, "regression_results.csv")
results_df.to_csv(results_csv, index=False)
print(f"\nSaved metrics table to: {results_csv}")

# 6. Pick and save the best model (lowest MAE) for each target
for target_name in ["systolic", "diastolic"]:
    sub = results_df[results_df["Target"] == target_name.capitalize()]
    best_row = sub.loc[sub["MAE"].idxmin()]
    best_name = best_row["Model"]
    best_model, best_scaled = saved_models[target_name][best_name]
    joblib.dump(
        {"name": best_name, "model": best_model, "scaled": best_scaled},
        os.path.join(MODEL_DIR, f"best_reg_{target_name}.joblib"),
    )
    print(f"Best {target_name} model: {best_name} (MAE={best_row['MAE']}, RMSE={best_row['RMSE']})")

# Always save Random Forest models for SHAP in Phase 6
joblib.dump(saved_models["systolic"]["Random Forest"][0], os.path.join(MODEL_DIR, "rf_reg_systolic.joblib"))
joblib.dump(saved_models["diastolic"]["Random Forest"][0], os.path.join(MODEL_DIR, "rf_reg_diastolic.joblib"))

# 7. Plot MAE & RMSE comparison chart
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
sns.barplot(x="Model", y="MAE", hue="Target", data=results_df, palette=["#2b6cb0", "#2f855a"], ax=axes[0])
axes[0].set_title("Regression MAE Comparison (lower is better)")
axes[0].set_ylabel("MAE (mmHg)")
axes[0].tick_params(axis="x", rotation=15)

sns.barplot(x="Model", y="RMSE", hue="Target", data=results_df, palette=["#2b6cb0", "#2f855a"], ax=axes[1])
axes[1].set_title("Regression RMSE Comparison (lower is better)")
axes[1].set_ylabel("RMSE (mmHg)")
axes[1].tick_params(axis="x", rotation=15)

plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "regression_comparison.png"), dpi=150)
plt.close()
print("Saved chart: outputs/charts/regression_comparison.png")
