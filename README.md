# BP-Net — Blood Pressure Prediction & Learning Dashboard

BP-Net is a Flask-based educational project that demonstrates machine-learning estimates of systolic blood pressure, diastolic blood pressure and a hypertension risk category from selected patient attributes.

> **Important:** BP-Net is a student/educational project, not a medical device and not a diagnostic service. Its predictions are estimates only. Do not use them to make treatment decisions, change medication, or delay care. A qualified healthcare professional must interpret real measurements and decide treatment.

## What the application includes

- Account registration, login and logout.
- Patient-detail form with automatic BMI calculation.
- Optional measured systolic and diastolic readings.
- Safety-symptom selection and rule-based warning messages.
- Machine-learning estimates and a readable result report.
- Educational lifestyle and follow-up information.
- Saved check history, date filters, trend chart and PDF report download.
- Model information through the About the model dialog.

## Run locally

### 1. Requirements

- Python 3.10 or newer recommended.
- pip.
- A modern browser.

### 2. Get the project and create a virtual environment

```bash
git clone https://github.com/saravanan-saro2009/bp-net.git
cd bp-net
python -m venv .venv
```

Activate it:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**Windows Command Prompt**
```bat
.venv\Scripts\activate.bat
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Start the Flask app

```bash
python app.py
```

Open **http://127.0.0.1:5000** in your browser. Register an account, sign in and open the dashboard.

## User guide

### A. Create an account

1. Open the local application address.
2. Choose **Register**.
3. Enter the requested account details and submit.
4. Sign in using the account you created.

Use a unique password and do not share your login credentials.

### B. Complete a check

1. Open **New Check**.
2. Enter age, gender, height, weight, cholesterol and glucose details.
3. BMI is calculated automatically from height and weight. It is shown as a supporting value, not a diagnosis.
4. The **Measured BP** section is optional. Enter both systolic and diastolic values from a blood-pressure monitor when available. Do not enter only one of the pair.
5. Select any listed warning symptoms that are actually present.
6. Select **Calculate Result**.
7. Read the result report. Note whether the report uses a measured reading or a model estimate.

### C. Understand the result

- **Measured BP** means the entered monitor reading is used for the BP category and related guidance.
- **Estimated BP** means the model's prediction is used. It is not a substitute for a monitor reading.
- **Model estimate / risk estimate** is generated from the entered patient details; it is not a confirmed diagnosis.
- The reference-range table explains the categories implemented by this educational project.
- Guidance text is general educational information. It is not a prescription or personal medical plan.

For a real health concern, use a validated monitor and contact a qualified healthcare professional. Seek urgent local medical help for severe symptoms or an emergency warning shown by the app.

### D. View history and download a report

1. Select **History** in the top navigation.
2. Review the trend chart and saved records.
3. Use **From** and **To** to filter by date. Choose **Clear** to remove the filters.
4. Select **PDF** for a saved record to download its report.

Keep downloaded reports private because they may contain sensitive health-related information.

### E. Learn about the model

Use **About the model** in the footer to see which trained models the application loads. The app's model estimates depend on the training data and model limitations; they should not be treated as clinical measurements.

## Project structure

```text
bp-net/
├── app.py                 # Flask routes, authentication, predictions and PDF reports
├── bp_guidance.py         # BP category and educational guidance rules
├── data/                  # Training datasets
├── models/                # Saved machine-learning models and metadata
├── outputs/               # Evaluation results and charts
├── reports/               # Project report draft
├── src/                   # Data preparation and model-training pipeline
├── static/
│   ├── app.js             # Browser interactions
│   └── style.css          # Responsive design system
├── templates/             # Jinja pages
├── tests/                 # Automated tests
└── requirements.txt
```

## Tests

Install the requirements, activate the virtual environment and run:

```bash
pytest -v
```

## Privacy and security notes

- This is a learning project. Do not deploy it with real patient information without a security, privacy and clinical review.
- Configure a strong secret key using an environment variable before deployment; do not commit credentials or secrets.
- Use HTTPS, secure session-cookie settings, access controls, backups and a privacy policy in any real deployment.
- Restrict access to the database and generated reports.
- Use synthetic or appropriately de-identified data for demonstrations.

## Project scope

BP-Net is software-only. It does not connect to a physical blood-pressure monitor or other medical sensor. The optional measured values are entered manually by the user.

## Disclaimer

BP-Net is for educational demonstration only. It does not diagnose, prevent, monitor or treat any disease. Machine-learning output can be inaccurate or unsuitable for an individual. Always rely on appropriate clinical assessment for health decisions.
