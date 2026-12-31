"""
Phase 6: SHAP Explainability Charts (Random Forest) & Model Metadata
Project: BP-Net - Blood Pressure Prediction

Uses a small sample (200 rows from X_test) so SHAP runs fast and clearly.
"""

import os
import json
import joblib
import shap
import pandas as pd
import matplotlib.pyplot as plt

MODEL_DIR = "models"
OUTPUT_DIR = "outputs"
CHART_DIR = "outputs/charts"
os.makedirs(CHART_DIR, exist_ok=True)

# 1. Load split data and saved Random Forest models
bundle = joblib.load(os.path.join(MODEL_DIR, "split_data.joblib"))
features = bundle["selected_features"]

# Small sample of 200 test rows for fast SHAP calculation
X_sample = bundle["X_test"][features].sample(n=200, random_state=42)

rf_sys = joblib.load(os.path.join(MODEL_DIR, "rf_reg_systolic.joblib"))
rf_dia = joblib.load(os.path.join(MODEL_DIR, "rf_reg_diastolic.joblib"))

# 2. Generate SHAP summary plot for Systolic BP
print("=== 1. COMPUTING SHAP FOR SYSTOLIC BP (200 test samples) ===")
explainer_sys = shap.TreeExplainer(rf_sys)
shap_values_sys = explainer_sys.shap_values(X_sample)

plt.figure(figsize=(8, 5))
shap.summary_plot(shap_values_sys, X_sample, show=False)
plt.title("SHAP Summary — Random Forest (Systolic BP)")
plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "shap_systolic.png"), dpi=150, bbox_inches="tight")
plt.close()
print("Saved: outputs/charts/shap_systolic.png")

# 3. Generate SHAP summary plot for Diastolic BP
print("=== 2. COMPUTING SHAP FOR DIASTOLIC BP (200 test samples) ===")
explainer_dia = shap.TreeExplainer(rf_dia)
shap_values_dia = explainer_dia.shap_values(X_sample)

plt.figure(figsize=(8, 5))
shap.summary_plot(shap_values_dia, X_sample, show=False)
plt.title("SHAP Summary — Random Forest (Diastolic BP)")
plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "shap_diastolic.png"), dpi=150, bbox_inches="tight")
plt.close()
print("Saved: outputs/charts/shap_diastolic.png")

# 4. Save unified model metadata JSON for Flask app and report
best_sys = joblib.load(os.path.join(MODEL_DIR, "best_reg_systolic.joblib"))
best_dia = joblib.load(os.path.join(MODEL_DIR, "best_reg_diastolic.joblib"))
best_clf = joblib.load(os.path.join(MODEL_DIR, "best_classifier.joblib"))

reg_df = pd.read_csv(os.path.join(OUTPUT_DIR, "regression_results.csv"))
clf_df = pd.read_csv(os.path.join(OUTPUT_DIR, "classification_results.csv"))

metadata = {
    "selected_features": features,
    "best_systolic_model": best_sys["name"],
    "best_diastolic_model": best_dia["name"],
    "best_classifier_model": best_clf["name"],
    "regression_results": reg_df.to_dict(orient="records"),
    "classification_results": clf_df.to_dict(orient="records"),
}

meta_path = os.path.join(MODEL_DIR, "model_metadata.json")
with open(meta_path, "w") as f:
    json.dump(metadata, f, indent=2)

print(f"\nSaved metadata to: {meta_path}")
print("Best models ready for Flask app:")
print(f"  - Systolic BP:  {best_sys['name']}")
print(f"  - Diastolic BP: {best_dia['name']}")
print(f"  - Hypertension: {best_clf['name']}")
