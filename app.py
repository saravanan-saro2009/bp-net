"""
BP-Net Flask Web Application (Upgraded UI + BP Type & Guidance)
Features:
- User Register / Login with hashed passwords (werkzeug)
- Patient input form with optional Measured BP fields
- Predicts Systolic BP, Diastolic BP, and Hypertension Risk (existing models unchanged)
- BP Type classification (Optimal, Normal, High normal, Grade 1/2/3, Low BP)
- Lifestyle guidance section on dashboard and inside the PDF report
- Emergency 108 alert when measured BP is 180/110 or higher
- History saved in SQLite database (bp_net.db) with safe column migration
- Offline-only UI (zero external CDNs)
- Runs on 127.0.0.1 with debug=False
"""

import io
import os
import json
import math
import sqlite3
import textwrap
from datetime import datetime
from functools import wraps

import joblib
import pandas as pd
from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, send_file
)
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas

from bp_guidance import (
    get_bp_assessment,
    normalize_symptoms,
    RED_FLAG_SYMPTOMS,
    RISK_ESTIMATE_LABEL,
    TREATMENT_NOTE,
    DISCLAIMER_NOTE,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "models")
DB_PATH = os.path.join(BASE_DIR, "bp_net.db")

app = Flask(__name__)
app.secret_key = os.environ.get("BP_NET_SECRET_KEY", "bp-net-diploma-dev-secret-change-me")

# ------------------------------------------------------------------
# Load trained ML models & metadata once when the app starts
# (Models are NOT retrained or modified.)
# ------------------------------------------------------------------
scaler = joblib.load(os.path.join(MODEL_DIR, "scaler_selected.joblib"))
best_sys_pkg = joblib.load(os.path.join(MODEL_DIR, "best_reg_systolic.joblib"))
best_dia_pkg = joblib.load(os.path.join(MODEL_DIR, "best_reg_diastolic.joblib"))
best_clf_pkg = joblib.load(os.path.join(MODEL_DIR, "best_classifier.joblib"))

with open(os.path.join(MODEL_DIR, "model_metadata.json"), "r") as f:
    MODEL_META = json.load(f)

FEATURE_COLS = MODEL_META["selected_features"]


# ------------------------------------------------------------------
# SQLite Database helpers (with safe migration for existing bp_net.db)
# ------------------------------------------------------------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            age_years REAL NOT NULL,
            gender INTEGER NOT NULL,
            height REAL NOT NULL,
            weight REAL NOT NULL,
            bmi REAL NOT NULL,
            cholesterol INTEGER NOT NULL,
            gluc INTEGER NOT NULL,
            alco INTEGER NOT NULL,
            pred_systolic REAL NOT NULL,
            pred_diastolic REAL NOT NULL,
            risk_level TEXT NOT NULL,
            risk_prob REAL NOT NULL,
            measured_systolic REAL,
            measured_diastolic REAL,
            bp_type TEXT,
            symptoms TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # Safely add new columns if upgrading an older bp_net.db
    existing_cols = {
        row["name"] for row in conn.execute("PRAGMA table_info(predictions)").fetchall()
    }
    if "measured_systolic" not in existing_cols:
        conn.execute("ALTER TABLE predictions ADD COLUMN measured_systolic REAL")
    if "measured_diastolic" not in existing_cols:
        conn.execute("ALTER TABLE predictions ADD COLUMN measured_diastolic REAL")
    if "bp_type" not in existing_cols:
        conn.execute("ALTER TABLE predictions ADD COLUMN bp_type TEXT")
    if "symptoms" not in existing_cols:
        conn.execute("ALTER TABLE predictions ADD COLUMN symptoms TEXT")

    conn.commit()
    conn.close()


init_db()


# ------------------------------------------------------------------
# Helper functions
# ------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def predict_bp(age_years, gender, height, weight, cholesterol, gluc, alco):
    """Run all three existing best ML models on a single patient's inputs."""
    bmi = round(weight / ((height / 100.0) ** 2), 2)

    row = pd.DataFrame([{
        "age_years": age_years,
        "gender": gender,
        "height": height,
        "weight": weight,
        "bmi": bmi,
        "cholesterol": cholesterol,
        "gluc": gluc,
        "alco": alco,
    }])[FEATURE_COLS]

    row_scaled = scaler.transform(row)

    # Systolic prediction
    X_sys = row_scaled if best_sys_pkg["scaled"] else row
    pred_sys = float(best_sys_pkg["model"].predict(X_sys)[0])

    # Diastolic prediction
    X_dia = row_scaled if best_dia_pkg["scaled"] else row
    pred_dia = float(best_dia_pkg["model"].predict(X_dia)[0])

    # Hypertension risk probability & class
    X_clf = row_scaled if best_clf_pkg["scaled"] else row
    clf = best_clf_pkg["model"]
    pred_cls = int(clf.predict(X_clf)[0])
    risk_prob = (
        float(clf.predict_proba(X_clf)[0][1]) * 100.0
        if hasattr(clf, "predict_proba")
        else (100.0 if pred_cls == 1 else 0.0)
    )

    if pred_sys >= 140 or pred_dia >= 90 or risk_prob >= 60:
        risk_level = "High Risk (Hypertension)"
    elif pred_sys >= 130 or pred_dia >= 85 or risk_prob >= 40:
        risk_level = "Moderate Risk"
    else:
        risk_level = "Normal / Low Risk"

    return {
        "bmi": bmi,
        "pred_systolic": round(pred_sys, 1),
        "pred_diastolic": round(pred_dia, 1),
        "risk_level": risk_level,
        "risk_prob": round(risk_prob, 1),
    }


def enrich_row(row):
    """Convert SQLite row to dict and attach BP type info (for older rows too)."""
    d = dict(row)
    m_sys = d.get("measured_systolic")
    m_dia = d.get("measured_diastolic")
    assessment = get_bp_assessment(
        d["pred_systolic"], d["pred_diastolic"], m_sys, m_dia,
        symptoms=d.get("symptoms"),
    )
    d["bp_type"] = d.get("bp_type") or assessment["bp_type"]["label"]
    d["bp_color"] = assessment["bp_type"]["color"]
    d["bp_bg"] = assessment["bp_type"]["bg"]
    d["is_measured"] = assessment["is_measured"]
    d["source_label"] = assessment["source_label"]
    d["is_emergency"] = assessment["is_emergency"]
    return d


def default_form_data():
    return {
        "age_years": "50",
        "gender": "1",
        "height": "165",
        "weight": "72",
        "cholesterol": "1",
        "gluc": "1",
        "alco": "0",
        "measured_sys": "",
        "measured_dia": "",
        "symptoms": [],
    }


def build_chart_data(rows):
    """Return oldest-to-newest list of up to 15 records for the offline chart."""
    recent_rev = list(reversed(rows[:15]))
    return [
        {
            "label": r["created_at"][5:16],  # MM-DD HH:MM
            "pred_sys": r["pred_systolic"],
            "pred_dia": r["pred_diastolic"],
            "meas_sys": r.get("measured_systolic"),
            "meas_dia": r.get("measured_diastolic"),
        }
        for r in recent_rev
    ]


# ------------------------------------------------------------------
# Routes
# ------------------------------------------------------------------
@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 4:
            flash("Username must be at least 3 characters and password at least 4.", "danger")
            return render_template("register.html")

        pw_hash = generate_password_hash(password)
        try:
            conn = get_db()
            conn.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (username, pw_hash, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            )
            conn.commit()
            conn.close()
            flash("Account created! Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That username is already taken.", "danger")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            flash(f"Welcome back, {user['username']}!", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    latest_result = None
    form_data = default_form_data()

    if request.method == "POST":
        symptom_keys = normalize_symptoms(request.form.getlist("symptoms"))
        form_data = {
            "age_years": request.form.get("age_years", "").strip(),
            "gender": request.form.get("gender", "1").strip(),
            "height": request.form.get("height", "").strip(),
            "weight": request.form.get("weight", "").strip(),
            "cholesterol": request.form.get("cholesterol", "1").strip(),
            "gluc": request.form.get("gluc", "1").strip(),
            "alco": request.form.get("alco", "0").strip(),
            "measured_sys": request.form.get("measured_sys", "").strip(),
            "measured_dia": request.form.get("measured_dia", "").strip(),
            "symptoms": symptom_keys,
        }

        try:
            age_years = float(form_data["age_years"])
            gender = int(form_data["gender"])
            height = float(form_data["height"])
            weight = float(form_data["weight"])
            cholesterol = int(form_data["cholesterol"])
            gluc = int(form_data["gluc"])
            alco = int(form_data["alco"])

            # Optional measured BP fields
            raw_ms = form_data["measured_sys"]
            raw_md = form_data["measured_dia"]
            measured_sys = None
            measured_dia = None
            validation_error = None

            if not (math.isfinite(age_years) and math.isfinite(height) and math.isfinite(weight)):
                validation_error = "Please enter valid finite numbers for age, height, and weight."
            elif not (18 <= age_years <= 100 and 120 <= height <= 220 and 30 <= weight <= 200):
                validation_error = "Please enter realistic age (18–100), height (120–220 cm), and weight (30–200 kg)."
            elif (raw_ms and not raw_md) or (raw_md and not raw_ms):
                validation_error = "Please enter both measured systolic and diastolic BP, or leave both blank."
            elif raw_ms and raw_md:
                measured_sys = float(raw_ms)
                measured_dia = float(raw_md)
                if not (math.isfinite(measured_sys) and math.isfinite(measured_dia)):
                    validation_error = "Measured BP values must be valid numbers."
                elif measured_dia >= measured_sys:
                    validation_error = "Measured diastolic BP must be lower than systolic BP."
                elif not (50 <= measured_sys <= 300 and 30 <= measured_dia <= 200):
                    validation_error = (
                        "Measured BP values are unrealistic. Enter systolic between 50–300 mmHg "
                        "and diastolic between 30–200 mmHg."
                    )
                elif (measured_sys - measured_dia) < 10:
                    validation_error = (
                        "Measured BP values are unrealistic (systolic must be at least 10 mmHg "
                        "higher than diastolic)."
                    )

            if validation_error:
                flash(validation_error, "danger")
            else:
                result = predict_bp(age_years, gender, height, weight, cholesterol, gluc, alco)
                assessment = get_bp_assessment(
                    result["pred_systolic"], result["pred_diastolic"],
                    measured_sys, measured_dia,
                    symptoms=symptom_keys,
                )
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                symptoms_csv = ",".join(symptom_keys)

                conn = get_db()
                cur = conn.execute("""
                    INSERT INTO predictions (
                        user_id, age_years, gender, height, weight, bmi,
                        cholesterol, gluc, alco, pred_systolic, pred_diastolic,
                        risk_level, risk_prob, measured_systolic, measured_diastolic,
                        bp_type, symptoms, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    session["user_id"], age_years, gender, height, weight, result["bmi"],
                    cholesterol, gluc, alco, result["pred_systolic"], result["pred_diastolic"],
                    result["risk_level"], result["risk_prob"], measured_sys, measured_dia,
                    assessment["bp_type"]["label"], symptoms_csv, now
                ))
                conn.commit()
                result["id"] = cur.lastrowid
                result["created_at"] = now
                result["measured_systolic"] = measured_sys
                result["measured_diastolic"] = measured_dia
                result["symptoms"] = symptom_keys
                result["assessment"] = assessment
                conn.close()
                latest_result = result
        except (ValueError, KeyError):
            flash("Please fill in all required fields with valid numbers.", "danger")

    conn = get_db()
    raw_rows = conn.execute(
        "SELECT * FROM predictions WHERE user_id = ? ORDER BY id DESC LIMIT 15",
        (session["user_id"],),
    ).fetchall()
    total_count = conn.execute(
        "SELECT COUNT(*) FROM predictions WHERE user_id = ?",
        (session["user_id"],),
    ).fetchone()[0]
    conn.close()

    enriched = [enrich_row(r) for r in raw_rows]
    recent = enriched[:5]
    chart_data = build_chart_data(enriched)

    return render_template(
        "dashboard.html",
        latest=latest_result,
        recent=recent,
        total_count=total_count,
        chart_data=chart_data,
        meta=MODEL_META,
        form_data=form_data,
        risk_estimate_label=RISK_ESTIMATE_LABEL,
        red_flag_symptoms=RED_FLAG_SYMPTOMS,
        active_page="dashboard",
    )


@app.route("/guide")
@login_required
def user_guide():
    return render_template("guide.html", active_page="guide", meta=MODEL_META)


@app.route("/history")
@login_required
def history():
    conn = get_db()
    raw_rows = conn.execute(
        "SELECT * FROM predictions WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()
    conn.close()

    rows = [enrich_row(r) for r in raw_rows]
    chart_data = build_chart_data(rows)
    return render_template(
        "history.html",
        rows=rows,
        chart_data=chart_data,
        active_page="history",
    )


def draw_wrapped_text(pdf, text, x, y, width_chars=82, line_height=13, min_y=60):
    """Draw wrapped text and return updated y coordinate, adding a page if needed."""
    for line in textwrap.wrap(text, width=width_chars):
        if y < min_y:
            pdf.showPage()
            pdf.setFont("Helvetica", 9.5)
            y = A4[1] - 55
        pdf.drawString(x, y, line)
        y -= line_height
    return y


@app.route("/report/<int:pred_id>")
@login_required
def download_report(pred_id):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM predictions WHERE id = ? AND user_id = ?",
        (pred_id, session["user_id"]),
    ).fetchone()
    conn.close()

    if not row:
        flash("Report not found.", "danger")
        return redirect(url_for("history"))

    r = dict(row)
    assessment = get_bp_assessment(
        r["pred_systolic"], r["pred_diastolic"],
        r.get("measured_systolic"), r.get("measured_diastolic"),
        symptoms=r.get("symptoms"),
    )
    bp_type = assessment["bp_type"]
    guidance = assessment["guidance"]

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Header bar
    pdf.setFillColor(colors.HexColor("#0f4c5c"))
    pdf.rect(0, height - 82, width, 82, fill=1, stroke=0)
    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(45, height - 42, "BP-Net: Blood Pressure Report")
    pdf.setFont("Helvetica", 9.5)
    pdf.drawString(
        45, height - 62,
        f"Report #{r['id']}   |   Date: {r['created_at']}   |   User: {session['username']}"
    )

    # Disclaimer strip
    y = height - 104
    pdf.setFillColor(colors.HexColor("#fef3c7"))
    pdf.rect(45, y - 6, width - 90, 22, fill=1, stroke=0)
    pdf.setFillColor(colors.HexColor("#92400e"))
    pdf.setFont("Helvetica-Bold", 9.5)
    pdf.drawString(54, y + 1, f"{DISCLAIMER_NOTE}  {TREATMENT_NOTE}")
    pdf.setFillColor(colors.HexColor("#1f2937"))
    y -= 28

    # Red emergency warning box at top of PDF (high BP >= 180/110, low BP < 70/< 40, or warning symptoms)
    if assessment["is_emergency"]:
        wrapped_em = textwrap.wrap(assessment["emergency_text"], width=92)
        box_h = 26 + len(wrapped_em) * 11
        pdf.setFillColor(colors.HexColor("#fee2e2"))
        pdf.setStrokeColor(colors.HexColor("#991b1b"))
        pdf.rect(45, y - (box_h - 10), width - 90, box_h, fill=1, stroke=1)
        pdf.setFillColor(colors.HexColor("#991b1b"))
        pdf.setFont("Helvetica-Bold", 10.5)
        pdf.drawString(54, y - 4, assessment["emergency_title"])
        pdf.setFont("Helvetica", 8.8)
        em_y = y - 18
        for line in wrapped_em:
            pdf.drawString(54, em_y, line)
            em_y -= 11
        pdf.setFillColor(colors.HexColor("#1f2937"))
        y -= (box_h + 12)

    # Patient Input Summary
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(45, y, "1. Patient Input Summary")
    pdf.line(45, y - 4, width - 45, y - 4)
    y -= 20
    pdf.setFont("Helvetica", 10)
    gender_label = "Male" if r["gender"] == 2 else "Female"
    level_map = {1: "Normal", 2: "Above Normal", 3: "Well Above Normal"}
    col1 = [
        f"Age: {r['age_years']} years",
        f"Gender: {gender_label}",
        f"Height: {r['height']} cm",
        f"Weight: {r['weight']} kg",
    ]
    col2 = [
        f"BMI: {r['bmi']}",
        f"Cholesterol: {level_map.get(r['cholesterol'], r['cholesterol'])}",
        f"Glucose: {level_map.get(r['gluc'], r['gluc'])}",
        f"Alcohol Intake: {'Yes' if r['alco'] == 1 else 'No'}",
    ]
    for c1, c2 in zip(col1, col2):
        pdf.drawString(55, y, c1)
        pdf.drawString(290, y, c2)
        y -= 16

    # Prediction & BP Type
    y -= 10
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(45, y, "2. Blood Pressure Results & Type")
    pdf.line(45, y - 4, width - 45, y - 4)
    y -= 22
    pdf.setFont("Helvetica", 10.5)
    pdf.drawString(55, y, f"Predicted BP (ML Model):   {r['pred_systolic']} / {r['pred_diastolic']} mmHg")
    y -= 17
    if assessment["is_measured"]:
        pdf.drawString(55, y, f"Measured BP (Entered):     {r['measured_systolic']} / {r['measured_diastolic']} mmHg")
        y -= 17
        if assessment["symptoms"]:
            pdf.drawString(55, y, f"Warning symptoms:          {', '.join(assessment['symptoms'])}")
            y -= 17
    else:
        pdf.drawString(
            55, y,
            f"{RISK_ESTIMATE_LABEL}: {r['risk_level']} ({r['risk_prob']}%)"
        )
        y -= 20

    # Coloured BP Type badge line
    pdf.setFillColor(colors.HexColor(bp_type["bg"]))
    pdf.rect(55, y - 8, width - 110, 26, fill=1, stroke=0)
    pdf.setFillColor(colors.HexColor(bp_type["color"]))
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(65, y + 1, f"BP Type: {bp_type['label']}   ({assessment['source_label']})")
    pdf.setFillColor(colors.HexColor("#1f2937"))
    y -= 26

    # Guidance Section
    y -= 6
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawString(45, y, f"3. Lifestyle & Follow-Up Guidance ({bp_type['label']})")
    pdf.line(45, y - 4, width - 45, y - 4)
    y -= 20

    guidance_items = [
        ("Diet", guidance["diet"]),
        ("Salt", guidance["salt"]),
        ("Exercise", guidance["exercise"]),
        ("Weight", guidance["weight"]),
        ("Sleep", guidance["sleep"]),
        ("Alcohol", guidance["alcohol"]),
        ("When to recheck", guidance["recheck"]),
        ("When to see a doctor", guidance["doctor"]),
    ]

    for title, text in guidance_items:
        if y < 85:
            pdf.showPage()
            y = height - 55
        pdf.setFont("Helvetica-Bold", 9.8)
        pdf.drawString(55, y, f"{title}:")
        pdf.setFont("Helvetica", 9.5)
        y = draw_wrapped_text(pdf, text, 175, y, width_chars=66, line_height=12.5)
        y -= 6

    # Models used
    y -= 10
    if y < 95:
        pdf.showPage()
        y = height - 55
    pdf.setFont("Helvetica-Bold", 10.5)
    pdf.drawString(45, y, "Models Used")
    y -= 15
    pdf.setFont("Helvetica", 9)
    pdf.drawString(
        55, y,
        f"Systolic: {MODEL_META['best_systolic_model']}   |   "
        f"Diastolic: {MODEL_META['best_diastolic_model']}   |   "
        f"Classifier: {MODEL_META['best_classifier_model']}"
    )

    # Footer
    pdf.setFont("Helvetica-Oblique", 8.5)
    pdf.setFillColor(colors.HexColor("#4b5563"))
    pdf.drawString(45, 36, f"Generated by BP-Net Diploma Project. {DISCLAIMER_NOTE} {TREATMENT_NOTE}")
    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"bp_net_report_{r['id']}.pdf",
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
