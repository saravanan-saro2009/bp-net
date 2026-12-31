# BP-Net: A Machine Learning Framework for Blood Pressure Prediction
*(Diploma Project Report Draft)*

> **Disclaimer:** Educational project, not medical advice.

---

## 1. Abstract
Hypertension (high blood pressure) is a major risk factor for cardiovascular disease. **BP-Net** is a software-only machine learning framework that estimates systolic (`ap_hi`) and diastolic (`ap_lo`) blood pressure and classifies hypertension risk (`systolic >= 140` or `diastolic >= 90`) using basic patient measurements and lifestyle features from the Kaggle Cardiovascular Disease dataset (`70,000` raw records, `68,587` cleaned records). The framework is deployed as a responsive Flask web application with user authentication, SQLite prediction history, and downloadable PDF reports.

---

## 2. Data Flow Diagram

```mermaid
flowchart LR
    A["Raw CSV<br/>(cardio_train.csv)"] --> B["Phase 2: Cleaning<br/>age->years, BMI,<br/>remove impossible values"]
    B --> C["Phase 3: Split 80/20<br/>StandardScaler (train only)<br/>& RFE (top 8 features)"]
    C --> D["Phase 4: Regression<br/>Linear, RF, XGBoost, MLP<br/>(MAE & RMSE)"]
    C --> E["Phase 5: Classification<br/>SMOTE (train only)<br/>LogReg, RF, XGBoost, MLP"]
    D --> F["Phase 6: SHAP Charts<br/>& Save Best Models"]
    E --> F
    F --> G["Phase 7: Flask Web App<br/>Login, Predict, SQLite,<br/>PDF Report Download"]
```

---

## 3. Dataset & Cleaning Summary (Phase 2)
- **Source:** Kaggle — `sulianova/cardiovascular-disease-dataset` (`cardio_train.csv`, semicolon separated)
- **Raw rows:** 70,000 × 13 columns (0 missing values)
- **Engineered features:**
  - `age_years = age / 365.25`
  - `bmi = weight / (height / 100)^2`
  - `hypertension = 1` if `ap_hi >= 140` or `ap_lo >= 90`, else `0`
- **Rows removed:**
  - Exact duplicates: `24`
  - Impossible BP (`ap_hi` not in 60–250, `ap_lo` not in 40–150, or `ap_hi <= ap_lo`): `1,333`
  - Impossible height (`<120` or `>220` cm): `50`
  - Impossible weight (`<30` or `>200` kg): `6`
  - **Total removed:** `1,413 (2.02%)`
- **Cleaned rows:** **68,587** (Normal: 45,066 / 65.71%, Hypertension: 23,521 / 34.29%)

---

## 4. Feature Engineering & RFE (Phase 3)
- **Leaky columns strictly excluded:** `ap_hi`, `ap_lo`, `cardio`
- **Train / Test split (before scaling & RFE):** 54,869 train (80%) / 13,718 test (20%), stratified by `hypertension`.
- **Top 8 features selected by RFE:** `age_years`, `gender`, `height`, `weight`, `bmi`, `cholesterol`, `gluc`, `alco`
- **Eliminated features:** `smoke`, `active`

---

## 5. Results Tables (Real Test-Set Numbers)

### 5.1 Regression Models (Phase 4)
| Target | Model | MAE (mmHg) | RMSE (mmHg) |
|---|---|---:|---:|
| Systolic (`ap_hi`) | Linear Regression | 11.458 | 15.342 |
| Systolic (`ap_hi`) | Random Forest | 11.497 | 15.402 |
| **Systolic (`ap_hi`)** | **XGBoost (Best)** | **11.442** | **15.322** |
| Systolic (`ap_hi`) | ANN (MLP) | 11.476 | 15.351 |
| **Diastolic (`ap_lo`)** | **Linear Regression (Best)** | **6.497** | **8.890** |
| Diastolic (`ap_lo`) | Random Forest | 6.526 | 8.907 |
| Diastolic (`ap_lo`) | XGBoost | 6.500 | 8.871 |
| Diastolic (`ap_lo`) | ANN (MLP) | 6.528 | 8.889 |

### 5.2 Hypertension Classification Models (Phase 5, SMOTE on Train Only)
| Model | Accuracy | Precision | Recall | F1 Score |
|---|---:|---:|---:|---:|
| Logistic Regression | 0.6612 | 0.5049 | 0.6193 | 0.5562 |
| Random Forest | 0.6520 | 0.4942 | 0.6395 | 0.5576 |
| XGBoost | 0.6510 | 0.4933 | 0.6454 | 0.5592 |
| **ANN (MLP) (Best)** | **0.6508** | **0.4932** | **0.6688** | **0.5677** |

---

## 6. Screenshots & Charts List
Include the following images in your final printed report/slides:
1. `outputs/charts/bp_distribution.png` — Systolic & diastolic histograms after cleaning
2. `outputs/charts/hypertension_counts.png` — Normal vs Hypertension class balance
3. `outputs/charts/bp_by_age_group.png` — Average BP across age groups
4. `outputs/charts/correlation_heatmap.png` — Feature correlation heatmap
5. `outputs/charts/rfe_feature_ranking.png` — RFE ranking for both BP targets
6. `outputs/charts/regression_comparison.png` — MAE & RMSE bar chart
7. `outputs/charts/confusion_matrices.png` — 2×2 confusion matrices (test set)
8. `outputs/charts/shap_systolic.png` — SHAP feature impact for systolic BP
9. `outputs/charts/shap_diastolic.png` — SHAP feature impact for diastolic BP
10. Flask web app screenshots: Login page, Register page, Dashboard (with prediction), History table, and downloaded PDF report.

---

## 7. Limitations
1. **No real-time physiological signals:** Because BP-Net is software-only and uses only basic demographic/lifestyle inputs (no PPG, ECG, or cuff sensor), it cannot capture sudden stress, medication, or daily BP fluctuations.
2. **Moderate predictive accuracy:** Real-world MAE is ~11.4 mmHg (systolic) and ~6.5 mmHg (diastolic), and classification F1 is ~0.57. This is expected when predicting BP without clinical vitals.
3. **Self-reported & noisy data:** Even after removing impossible values, some lifestyle columns (`smoke`, `alco`, `active`) are self-reported and may contain errors.
4. **Educational use only:** This system is built for academic demonstration and **must not** be used for medical diagnosis or treatment.
