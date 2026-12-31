"""
Phase 2: Data Inspection, Cleaning, and Exploratory Charts (EDA)
Project: BP-Net - Blood Pressure Prediction
"""

import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# Set a clean visual style for all charts
sns.set_theme(style="whitegrid")

# Paths
DATA_PATH = "data/cardio_train.csv"
CLEANED_PATH = "data/cardio_cleaned.csv"
CHART_DIR = "outputs/charts"
os.makedirs(CHART_DIR, exist_ok=True)

# 1. Load the raw dataset (semicolon separated)
print("=== 1. LOADING RAW DATASET ===")
df = pd.read_csv(DATA_PATH, sep=";")
print(f"Raw shape: {df.shape[0]} rows, {df.shape[1]} columns")
print("Columns:", list(df.columns))
print("\nFirst 5 rows:")
print(df.head())

print("\nMissing values per column:")
print(df.isnull().sum())

print("\nRaw summary statistics (key columns):")
print(df[["age", "height", "weight", "ap_hi", "ap_lo"]].describe().round(2))

# 2. Drop the 'id' column (not useful for prediction)
if "id" in df.columns:
    df = df.drop(columns=["id"])

# 3. Convert age from days to years
df["age_years"] = (df["age"] / 365.25).round(1)

# 4. Create BMI from height (cm) and weight (kg)
# Formula: BMI = weight (kg) / (height (m))^2
df["bmi"] = (df["weight"] / ((df["height"] / 100.0) ** 2)).round(2)

# 5. Clean impossible values step by step and count removed rows
print("\n=== 2. DATA CLEANING REPORT ===")
start_rows = len(df)

# Remove exact duplicate rows
dupes_count = df.duplicated().sum()
df = df.drop_duplicates()
print(f"Removed exact duplicates: {dupes_count} rows")

# Remove impossible systolic / diastolic blood pressure
# Valid medical ranges used:
#   ap_hi (systolic):  60 to 250 mmHg
#   ap_lo (diastolic): 40 to 150 mmHg
#   and systolic must be strictly greater than diastolic (ap_hi > ap_lo)
before_bp = len(df)
df = df[(df["ap_hi"] >= 60) & (df["ap_hi"] <= 250)]
df = df[(df["ap_lo"] >= 40) & (df["ap_lo"] <= 150)]
df = df[df["ap_hi"] > df["ap_lo"]]
removed_bp = before_bp - len(df)
print(f"Removed impossible BP (ap_hi/ap_lo): {removed_bp} rows")

# Remove impossible height (120 cm to 220 cm)
before_ht = len(df)
df = df[(df["height"] >= 120) & (df["height"] <= 220)]
removed_ht = before_ht - len(df)
print(f"Removed impossible height (<120 or >220 cm): {removed_ht} rows")

# Remove impossible weight (30 kg to 200 kg)
before_wt = len(df)
df = df[(df["weight"] >= 30) & (df["weight"] <= 200)]
removed_wt = before_wt - len(df)
print(f"Removed impossible weight (<30 or >200 kg): {removed_wt} rows")

# 6. Create binary hypertension target
# Rule: Hypertension = 1 if systolic >= 140 OR diastolic >= 90
df["hypertension"] = ((df["ap_hi"] >= 140) | (df["ap_lo"] >= 90)).astype(int)

# Summary of cleaning
end_rows = len(df)
total_removed = start_rows - end_rows
print(f"\nTotal rows before cleaning: {start_rows}")
print(f"Total rows removed:         {total_removed} ({total_removed/start_rows*100:.2f}%)")
print(f"Total rows after cleaning:  {end_rows}")

print("\nHypertension class balance:")
counts = df["hypertension"].value_counts().sort_index()
for label, cnt in counts.items():
    name = "Normal (0)" if label == 0 else "Hypertension (1)"
    print(f"  {name}: {cnt} rows ({cnt/end_rows*100:.2f}%)")

# Save cleaned dataset
df.to_csv(CLEANED_PATH, index=False)
print(f"\nSaved cleaned dataset to: {CLEANED_PATH}")

# 7. Generate EDA Charts
print("\n=== 3. GENERATING CHARTS ===")

# Chart 1: Systolic & Diastolic BP distribution
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
sns.histplot(df["ap_hi"], bins=30, kde=True, color="#2b6cb0", ax=axes[0])
axes[0].axvline(140, color="red", linestyle="--", label="Hypertension (140)")
axes[0].set_title("Systolic BP (ap_hi) Distribution")
axes[0].set_xlabel("Systolic BP (mmHg)")
axes[0].legend()

sns.histplot(df["ap_lo"], bins=25, kde=True, color="#2f855a", ax=axes[1])
axes[1].axvline(90, color="red", linestyle="--", label="Hypertension (90)")
axes[1].set_title("Diastolic BP (ap_lo) Distribution")
axes[1].set_xlabel("Diastolic BP (mmHg)")
axes[1].legend()

plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "bp_distribution.png"), dpi=150)
plt.close()

# Chart 2: Hypertension class count
plt.figure(figsize=(6, 4.5))
ax = sns.countplot(x="hypertension", data=df, hue="hypertension", palette=["#38a169", "#e53e3e"], legend=False)
plt.xticks([0, 1], ["Normal (0)", "Hypertension (1)"])
plt.title("Hypertension Class Distribution")
plt.xlabel("Blood Pressure Status")
plt.ylabel("Number of Patients")
for p in ax.patches:
    ax.annotate(f"{int(p.get_height()):,}",
                (p.get_x() + p.get_width() / 2., p.get_height()),
                ha="center", va="bottom", fontsize=10, fontweight="bold")
plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "hypertension_counts.png"), dpi=150)
plt.close()

# Chart 3: Average BP by Age Group
df["age_group"] = pd.cut(df["age_years"], bins=[25, 35, 45, 55, 65, 70],
                         labels=["25-35", "35-45", "45-55", "55-65", "65+"])
age_bp = df.groupby("age_group", observed=False)[["ap_hi", "ap_lo"]].mean().reset_index()

plt.figure(figsize=(8, 4.5))
plt.plot(age_bp["age_group"].astype(str), age_bp["ap_hi"], marker="o", linewidth=2.5, label="Avg Systolic (ap_hi)", color="#2b6cb0")
plt.plot(age_bp["age_group"].astype(str), age_bp["ap_lo"], marker="s", linewidth=2.5, label="Avg Diastolic (ap_lo)", color="#2f855a")
plt.title("Average Blood Pressure by Age Group")
plt.xlabel("Age Group (Years)")
plt.ylabel("Blood Pressure (mmHg)")
plt.legend()
plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "bp_by_age_group.png"), dpi=150)
plt.close()

# Chart 4: Correlation heatmap (excluding 'age' in days and 'age_group')
corr_cols = ["age_years", "gender", "height", "weight", "bmi",
             "cholesterol", "gluc", "smoke", "alco", "active",
             "ap_hi", "ap_lo", "hypertension"]
plt.figure(figsize=(10, 8))
sns.heatmap(df[corr_cols].corr(), annot=True, fmt=".2f", cmap="coolwarm", center=0, square=True)
plt.title("Correlation Heatmap (Cleaned Features & Targets)")
plt.tight_layout()
plt.savefig(os.path.join(CHART_DIR, "correlation_heatmap.png"), dpi=150)
plt.close()

print("Charts saved to outputs/charts/:")
for f in sorted(os.listdir(CHART_DIR)):
    print(f"  - {f}")
