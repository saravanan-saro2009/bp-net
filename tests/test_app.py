"""
Automated Tests for BP-Net Clinical Hospital UI, BP Type, Guidance & PDF Report.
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


def test_login_page_offline_and_footer_disclaimer(client):
    res = client.get("/login")
    assert res.status_code == 200
    assert b"https://" not in res.data
    assert b"http://" not in res.data
    assert b"Educational project, not medical advice" in res.data
    assert b"A doctor decides treatment" in res.data


def test_dashboard_report_history_filter_and_pdf(client):
    # Register & login
    client.post("/register", data={"username": "saro", "password": "secret"}, follow_redirects=True)
    res = client.post("/login", data={"username": "saro", "password": "secret"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Patient details" in res.data
    assert b"Measured BP (optional)" in res.data
    assert b"About the model" in res.data

    # 1. Prediction WITHOUT measured BP -> Estimated label + reference table + guidance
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
    assert b"Estimated type, confirm with a BP monitor" in res.data
    assert b"Reference range" in res.data
    assert b"Guidance" in res.data
    assert b"A doctor decides treatment." in res.data
    assert b"Download PDF" in res.data

    # 2. Prediction WITH measured BP 185/112 -> Grade 3 + 108 emergency notice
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

    # 3. History page has date filter & simple line chart
    res = client.get("/history")
    assert res.status_code == 200
    assert b"filter-from" in res.data
    assert b"filter-to" in res.data
    assert b"bpHistoryChart" in res.data
    assert b"Grade 3 hypertension" in res.data
    assert b"185.0 / 112.0 mmHg" in res.data

    # 4. PDF download succeeds
    res = client.get("/report/2")
    assert res.status_code == 200
    assert res.mimetype == "application/pdf"
    assert res.data.startswith(b"%PDF")


def test_assessment_guidance_fields():
    a = get_bp_assessment(122, 78, measured_sys=None, measured_dia=None)
    assert a["is_estimated"] is True
    assert a["source_label"] == "Estimated type, confirm with a BP monitor"
    assert a["risk_estimate_label"] == "Model estimate (from patient details only)"
    for key in ["diet", "salt", "exercise", "weight", "sleep", "alcohol", "recheck", "doctor"]:
        assert key in a["guidance"] and len(a["guidance"][key]) > 5


def _extract_pdf_text(pdf_bytes):
    """Decompress ASCII85+FlateDecode streams from a ReportLab PDF and return text."""
    import base64
    import re
    import zlib

    chunks = []
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\n?endstream", pdf_bytes, re.DOTALL):
        raw = match.group(1)
        data = raw
        try:
            data = base64.a85decode(raw.strip(), adobe=True)
        except Exception:
            pass
        try:
            data = zlib.decompress(data)
        except zlib.error:
            pass
        chunks.append(
            data.decode("latin-1", errors="ignore")
            .replace(r"\(", "(")
            .replace(r"\)", ")")
        )
    return "\n".join(chunks)


def _login(client, username="saro", password="secret"):
    client.post("/register", data={"username": username, "password": password}, follow_redirects=True)
    return client.post("/login", data={"username": username, "password": password}, follow_redirects=True)


def test_ml_risk_label_separate_and_hidden_when_measured(client):
    _login(client)

    # Without measured BP: ML risk is labeled "Model estimate (from patient details only)"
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
    assert b"Model estimate (from patient details only)" in res.data

    pdf_res = client.get("/report/1")
    assert pdf_res.status_code == 200
    pdf_text = _extract_pdf_text(pdf_res.data)
    assert "Model estimate (from patient details only)" in pdf_text

    # With measured BP: model's risk label and probability are NOT shown
    res = client.post("/dashboard", data={
        "age_years": "52",
        "gender": "2",
        "height": "172",
        "weight": "80",
        "cholesterol": "2",
        "gluc": "1",
        "alco": "0",
        "measured_sys": "118",
        "measured_dia": "76",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Optimal" in res.data
    assert b"Based on your measured BP" in res.data
    assert b"Model estimate (from patient details only)" not in res.data
    assert b"Risk probability:" not in res.data
    assert b"Risk Label" not in res.data
    assert b"High Risk (Hypertension)" not in res.data
    assert b"Moderate Risk" not in res.data
    assert b"Normal / Low Risk" not in res.data

    pdf_res = client.get("/report/2")
    assert pdf_res.status_code == 200
    pdf_text = _extract_pdf_text(pdf_res.data)
    assert "Measured BP (Entered):" in pdf_text
    assert "Hypertension Risk Level:" not in pdf_text
    assert "Model estimate (from patient details only)" not in pdf_text


def test_low_bp_guidance_and_emergency_box(client):
    _login(client)

    # Low BP (below 90/60) without emergency thresholds or symptoms
    res = client.post("/dashboard", data={
        "age_years": "35",
        "gender": "1",
        "height": "160",
        "weight": "55",
        "cholesterol": "1",
        "gluc": "1",
        "alco": "0",
        "measured_sys": "85",
        "measured_dia": "55",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Low BP" in res.data
    assert b"Recheck your blood pressure" in res.data
    assert b"See a doctor" in res.data
    assert b"Get emergency care now, call 108" not in res.data

    # Severe low BP (< 70 systolic) -> red emergency box on dashboard and in PDF
    res = client.post("/dashboard", data={
        "age_years": "35",
        "gender": "1",
        "height": "160",
        "weight": "55",
        "cholesterol": "1",
        "gluc": "1",
        "alco": "0",
        "measured_sys": "65",
        "measured_dia": "45",
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"alert-emergency" in res.data
    assert b"Get emergency care now, call 108" in res.data
    # Emergency box appears at the top of the result, before the BP reading
    assert res.data.index(b"Get emergency care now, call 108") < res.data.index(b"bp-reading")

    pdf_res = client.get("/report/2")
    assert pdf_res.status_code == 200
    pdf_text = _extract_pdf_text(pdf_res.data)
    assert "Get emergency care now, call 108" in pdf_text
    assert pdf_text.index("Get emergency care now, call 108") < pdf_text.index("1. Patient Input Summary")

    # Severe low BP (< 40 diastolic) -> emergency box
    a = get_bp_assessment(118, 76, measured_sys=85, measured_dia=35)
    assert a["is_emergency"] is True
    assert a["is_low_emergency"] is True
    assert a["emergency_title"] == "Get emergency care now, call 108"

    # Each red-flag symptom triggers emergency box in assessment, UI, and PDF
    for sym in ["fainting", "confusion", "chest_pain", "cold_clammy_skin"]:
        a = get_bp_assessment(118, 76, measured_sys=85, measured_dia=55, symptoms=[sym])
        assert a["is_emergency"] is True
        assert a["emergency_title"] == "Get emergency care now, call 108"

    res = client.post("/dashboard", data={
        "age_years": "35",
        "gender": "1",
        "height": "160",
        "weight": "55",
        "cholesterol": "1",
        "gluc": "1",
        "alco": "0",
        "measured_sys": "88",
        "measured_dia": "58",
        "symptoms": ["fainting", "cold_clammy_skin"],
    }, follow_redirects=True)
    assert res.status_code == 200
    assert b"Get emergency care now, call 108" in res.data
    pdf_res = client.get("/report/3")
    pdf_text = _extract_pdf_text(pdf_res.data)
    assert "Get emergency care now, call 108" in pdf_text
    assert "Fainting" in pdf_text
    assert "Cold, clammy skin" in pdf_text


def test_form_keeps_submitted_values_after_calculating(client):
    _login(client)

    res = client.post("/dashboard", data={
        "age_years": "47",
        "gender": "2",
        "height": "180",
        "weight": "90",
        "cholesterol": "3",
        "gluc": "2",
        "alco": "1",
        "measured_sys": "126",
        "measured_dia": "80",
    }, follow_redirects=True)
    assert res.status_code == 200
    html = res.data.decode("utf-8")
    assert 'name="age_years" value="47"' in html
    assert 'option value="2" selected' in html
    assert 'name="height" value="180"' in html
    assert 'name="weight" value="90"' in html
    assert 'option value="3" selected' in html
    assert 'option value="1" selected' in html
    assert 'name="measured_sys" value="126"' in html
    assert 'name="measured_dia" value="80"' in html
    # Report BMI matches submitted height/weight (90 / 1.8^2 = 27.78)
    assert "27.78 kg/m" in html


@pytest.mark.parametrize("ms,md,expected_msg", [
    ("120", "120", b"diastolic BP must be lower than systolic BP"),
    ("80", "120", b"diastolic BP must be lower than systolic BP"),
    ("40", "25", b"unrealistic"),
    ("350", "120", b"unrealistic"),
    ("120", "25", b"unrealistic"),
    ("150", "210", b"diastolic BP must be lower than systolic BP"),
    ("250", "210", b"unrealistic"),
    ("120", "115", b"at least 10 mmHg"),
    ("nan", "70", b"valid numbers"),
    ("120", "", b"both measured systolic and diastolic"),
])
def test_rejects_invalid_and_unrealistic_measured_bp(client, ms, md, expected_msg):
    _login(client)

    res = client.post("/dashboard", data={
        "age_years": "45",
        "gender": "1",
        "height": "170",
        "weight": "70",
        "cholesterol": "1",
        "gluc": "1",
        "alco": "0",
        "measured_sys": ms,
        "measured_dia": md,
    }, follow_redirects=True)
    assert res.status_code == 200
    assert expected_msg in res.data
    assert b"Records: 0" in res.data
    # Form values are retained even after validation rejection
    assert b'name="height" value="170"' in res.data
    assert b'name="weight" value="70"' in res.data

