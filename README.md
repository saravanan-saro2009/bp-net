# BP-Net: A Machine Learning Framework for Blood Pressure Prediction

A beginner-friendly **college diploma project** that predicts systolic blood pressure (`ap_hi`), diastolic blood pressure (`ap_lo`), and hypertension risk from simple patient lifestyle and clinical attributes — **software only, no hardware or sensors**.

> **Disclaimer:** Educational project, not medical advice.

---

## Project Structure

```
bp_net/
├── data/
│   ├── cardio_train.csv          # Raw Kaggle dataset (semicolon separated)
│   └── cardio_cleaned.csv        # Cleaned dataset (68,587 rows)
├── src/
│   ├── phase2_cleaning.py        # Data cleaning & EDA charts
│   ├── phase3_features_rfe.py    # Train/test split, scaling & RFE
│   ├── phase4_regression.py      # Linear, RF, XGBoost, MLP regression
│   ├── phase5_classification.py  # Hypertension classification with SMOTE
│   └── phase6_shap_save.py       # SHAP charts & model metadata
├── models/                       # Saved best models, scalers & metadata
├── outputs/
│   ├── regression_results.csv    # Real regression MAE/RMSE table
│   ├── classification_results.csv# Real classification metrics table
│   └── charts/                   # All generated PNG charts
├── templates/                    # Flask HTML templates
├── static/style.css              # Responsive CSS styling
├── tests/test_app.py             # Automated pytest tests
├── reports/project_report_draft.md
├── app.py                        # Flask web application
└── requirements.txt              # Python dependencies
```

---

## How to Run (Step by Step)

1. **Open terminal in the project folder:**
   ```bash
   cd /home/antigravity/bp_net
   ```

2. **Activate the virtual environment:**
   ```bash
   source venv/bin/activate
   ```

3. **(Optional) Install packages if setting up on a new computer:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the ML pipeline scripts (already run for this project):**
   ```bash
   python src/phase2_cleaning.py
   python src/phase3_features_rfe.py
   python src/phase4_regression.py
   python src/phase5_classification.py
   python src/phase6_shap_save.py
   ```

5. **Run the automated tests:**
   ```bash
   pytest -v
   ```

6. **Start the Flask web app:**
   ```bash
   python app.py
   ```
   Then open `http://localhost:5000` in your browser, register a user, and predict blood pressure!
