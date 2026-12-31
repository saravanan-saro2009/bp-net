"""
Automated Tests for BP-Net 2026 HealthTech SaaS UI, BP Type, Guidance & PDF Report.
Run with: pytest -v
"""

import os
import sys
import tempfile
import pytest

# Add project root to import path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as bp_app
from bp_guidance import classify_bp, get_bp_assessment


@pytest.fixture
def client():
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    bp_app.DB_PATH = db_path
    bp_app.init_db()
    bp_app.app.config["TESTING"] = True

    with bp_app.app.test_client() as client:
        yield client

    os.close(db_fd)
    if os.path.exists(db_path):
        os.remove(db_path)


def test_bp_type_categories_and_higher_rule():
    assert classify_bp(115, 75)["label"] == "Optimal"
    assert classify_bp(125, 78)["label"] == "Normal"
    assert classify_bp(118, 82)["label"] == "Normal"
    assert classify_bp(135, 80)["label"] == "High normal"
    assert classify_bp(125, 87)["label"] == "High normal"
    assert classify_bp(145, 80)["label"] == "Grade 1 hypertension"
    assert classify_bp(125, 95)["label"] == "Grade 1 hypertension"
    assert classify_bp(165, 85)["label"] == "Grade 2 hypertension"
    assert classify_bp(130, 102)["label"] == "Grade 2 hypertension"
    assert classify_bp(182, 95)["label"] == "Grade 3 hypertension"
    assert classify_bp(145, 112)["label"] == "Grade 3 hypertension"
    assert classify_bp(85, 70)["label"] == "Low BP"
    assert classify_bp(105, 55)["label"] == "Low BP"
    # Higher category wins when systolic is high and diastolic is low
    assert classify_bp(145, 55)["label"] == "Grade 1 hypertension"


def test_login_page_fonts_theme_and_disclaimer(client):
    res = client.get("/login")
    assert res.status_code == 200
    assert b"Plus+Jakarta+Sans" in res.data
    assert b"family=Inter" in res.data
    assert b"theme-toggle" in res.data
    assert b"Educational project, not medical advice" in res.data
    assert b"A doctor decides treatment" in res.data


def test_dashboard_hero_sparkline_and_measured_180_110_flow(client):
    # Register & login
    client.post("/register", data={"username": "saro", "password": "secret"}, follow_redirects=True)
    res = client.post("/login", data={"username": "saro", "password": "secret"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Good day, saro" in res.data
    assert b"theme-toggle" in res.data

    # 1. Prediction WITHOUT measured BP -> Estimated label + Hero gauge + Sparkline
    res = client.post("/dashboard", data={
        "age_years": "52",
        "gender": "2",
        "height": "172",
        "weight": "80",
        "cholesterol": "2",
        "gluc": "1",
        "alco": "0",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"bp-gauge-needle" in res.data
    assert b"risk-bar-fill" in res.data
    assert b"bpSparklineChart" in res.data
    assert b"data-pdf-btn" in res.data
    assert b"Estimated type, confirm with a BP monitor" in res.data
    assert b"Lifestyle &amp; Follow-Up Guidance" in res.data
    assert b"A doctor decides treatment." in res.data

    # 2. Prediction WITH measured BP 185/112 -> Grade 3 + 108 Emergency Banner
    res = client.post("/dashboard", data={
        "age_years": "52",
        "gender": "2",
        "height": "172",
        "weight": "80",
        "cholesterol": "2",
        "gluc": "1",
        "alco": "0",
        "measured_sys": "185",
        "measured_dia": "112",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Grade 3 hypertension" in res.data
    assert b"call 108" in res.data
    assert b"5 minutes" in res.data

    # 3. History page renders interactive chart & both records
    res = client.get("/history")
    assert res.status_code == 200
    assert b"bpHistoryChart" in res.data
    assert b"Grade 3 hypertension" in res.data
    assert b"185.0 / 112.0" in res.data

    # 4. PDF report download for emergency record #2
    res = client.get("/report/2")
    assert res.status_code == 200
    assert res.mimetype == "application/pdf"
    assert res.data.startswith(b"%PDF")


def test_assessment_guidance_fields():
    a = get_bp_assessment(122, 78, measured_sys=None, measured_dia=None)
    assert a["is_estimated"] is True
    assert a["source_label"] == "Estimated type, confirm with a BP monitor"
    for key in ["diet", "salt", "exercise", "weight", "sleep", "alcohol", "recheck", "doctor"]:
        assert key in a["guidance"] and len(a["guidance"][key]) > 5
