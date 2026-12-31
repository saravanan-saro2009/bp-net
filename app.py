"""
Phase 7: BP-Net Flask Web Application
Features:
- User Register / Login with hashed passwords (werkzeug)
- Patient input form -> predicts Systolic BP, Diastolic BP, and Hypertension Risk
- History saved in SQLite database (bp_net.db)
- PDF report download using ReportLab
- Educational disclaimer on every page
"""

import io
import os
import json
import sqlite3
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
from reportlab.pdfgen import canvas

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "models")
DB_PATH = os.path.join(BASE_DIR, "bp_net.db")

app = Flask(__name__)
app.secret_key = os.environ.get("BP_NET_SECRET_KEY", "bp-net-diploma-dev-secret-change-me")

# ------------------------------------------------------------------
# Load trained ML models & metadata once when the app starts
# ------------------------------------------------------------------
scaler = joblib.load(os.path.join(MODEL_DIR, "scaler_selected.joblib"))
best_sys_pkg = joblib.load(os.path.join(MODEL_DIR, "best_reg_systolic.joblib"))
best_dia_pkg = joblib.load(os.path.join(MODEL_DIR, "best_reg_diastolic.joblib"))
best_clf_pkg = joblib.load(os.path.join(MODEL_DIR, "best_classifier.joblib"))

with open(os.path.join(MODEL_DIR, "model_metadata.json"), "r") as f:
    MODEL_META = json.load(f)

FEATURE_COLS = MODEL_META["selected_features"]


# ------------------------------------------------------------------
# SQLite Database helpers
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
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)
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
    """Run all three best ML models on a single patient's inputs."""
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
    risk_prob = float(clf.predict_proba(X_clf)[0][1]) * 100.0 if hasattr(clf, "predict_proba") else (100.0 if pred_cls == 1 else 0.0)

    # Simple risk label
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

    if request.method == "POST":
        try:
            age_years = float(request.form["age_years"])
            gender = int(request.form["gender"])
            height = float(request.form["height"])
            weight = float(request.form["weight"])
            cholesterol = int(request.form["cholesterol"])
            gluc = int(request.form["gluc"])
            alco = int(request.form["alco"])

            if not (18 <= age_years <= 100 and 120 <= height <= 220 and 30 <= weight <= 200):
                flash("Please enter realistic age (18-100), height (120-220 cm), and weight (30-200 kg).", "danger")
            else:
                result = predict_bp(age_years, gender, height, weight, cholesterol, gluc, alco)
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                conn = get_db()
                cur = conn.execute("""
                    INSERT INTO predictions (
                        user_id, age_years, gender, height, weight, bmi,
                        cholesterol, gluc, alco, pred_systolic, pred_diastolic,
                        risk_level, risk_prob, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    session["user_id"], age_years, gender, height, weight, result["bmi"],
                    cholesterol, gluc, alco, result["pred_systolic"], result["pred_diastolic"],
                    result["risk_level"], result["risk_prob"], now
                ))
                conn.commit()
                result["id"] = cur.lastrowid
                result["created_at"] = now
                conn.close()
                latest_result = result
        except (ValueError, KeyError):
            flash("Please fill in all fields with valid numbers.", "danger")

    conn = get_db()
    recent = conn.execute(
        "SELECT * FROM predictions WHERE user_id = ? ORDER BY id DESC LIMIT 5",
        (session["user_id"],),
    ).fetchall()
    conn.close()

    return render_template(
        "dashboard.html",
        latest=latest_result,
        recent=recent,
        meta=MODEL_META,
    )


@app.route("/history")
@login_required
def history():
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM predictions WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()
    conn.close()
    return render_template("history.html", rows=rows)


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

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Header
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, height - 60, "BP-Net: Blood Pressure Prediction Report")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, height - 80, f"Report ID: #{row['id']}   |   Date: {row['created_at']}   |   User: {session['username']}")
    pdf.line(50, height - 90, width - 50, height - 90)

    # Disclaimer
    pdf.setFont("Helvetica-Bold", 11)
    pdf.setFillColorRGB(0.75, 0.1, 0.1)
    pdf.drawString(50, height - 115, "Educational project, not medical advice.")
    pdf.setFillColorRGB(0, 0, 0)

    # Patient inputs
    y = height - 155
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "Patient Input Summary")
    y -= 22
    pdf.setFont("Helvetica", 11)
    gender_label = "Male" if row["gender"] == 2 else "Female"
    chol_map = {1: "Normal", 2: "Above Normal", 3: "Well Above Normal"}
    inputs = [
        f"Age: {row['age_years']} years",
        f"Gender: {gender_label}",
        f"Height: {row['height']} cm",
        f"Weight: {row['weight']} kg",
        f"BMI: {row['bmi']}",
        f"Cholesterol: {chol_map.get(row['cholesterol'], row['cholesterol'])}",
        f"Glucose: {chol_map.get(row['gluc'], row['gluc'])}",
        f"Alcohol Intake: {'Yes' if row['alco'] == 1 else 'No'}",
    ]
    for line in inputs:
        pdf.drawString(65, y, line)
        y -= 18

    # Prediction results
    y -= 15
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(50, y, "Prediction Results")
    y -= 22
    pdf.setFont("Helvetica", 12)
    pdf.drawString(65, y, f"Predicted Systolic BP (ap_hi):  {row['pred_systolic']} mmHg")
    y -= 20
    pdf.drawString(65, y, f"Predicted Diastolic BP (ap_lo): {row['pred_diastolic']} mmHg")
    y -= 20
    pdf.drawString(65, y, f"Hypertension Risk Level:        {row['risk_level']}")
    y -= 20
    pdf.drawString(65, y, f"Model Risk Probability:         {row['risk_prob']}%")

    # Models used
    y -= 35
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y, "Models Used")
    y -= 18
    pdf.setFont("Helvetica", 10)
    pdf.drawString(65, y, f"Systolic Model:  {MODEL_META['best_systolic_model']}")
    y -= 15
    pdf.drawString(65, y, f"Diastolic Model: {MODEL_META['best_diastolic_model']}")
    y -= 15
    pdf.drawString(65, y, f"Classifier:      {MODEL_META['best_classifier_model']}")

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(50, 45, "Generated by BP-Net Diploma Project. Educational project, not medical advice.")
    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"bp_net_report_{row['id']}.pdf",
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
