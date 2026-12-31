"""
Phase 8: Automated Tests for BP-Net Flask Application
Run with: pytest -v
"""

import os
import sys
import tempfile
import pytest

# Add project root to import path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import app as bp_app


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


def test_login_page_and_disclaimer(client):
    res = client.get("/login")
    assert res.status_code == 200
    assert b"Educational project, not medical advice" in res.data


def test_register_login_predict_history_pdf(client):
    # 1. Register new user
    res = client.post("/register", data={"username": "student1", "password": "secret"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Account created" in res.data

    # 2. Log in
    res = client.post("/login", data={"username": "student1", "password": "secret"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"Predict Blood Pressure" in res.data

    # 3. Make a prediction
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
    assert b"Latest Prediction Result" in res.data
    assert b"Systolic BP (mmHg)" in res.data
    assert b"Diastolic BP (mmHg)" in res.data

    # 4. Check history page
    res = client.get("/history")
    assert res.status_code == 200
    assert b"52.0" in res.data

    # 5. Download PDF report for prediction #1
    res = client.get("/report/1")
    assert res.status_code == 200
    assert res.mimetype == "application/pdf"
    assert res.data.startswith(b"%PDF")

    # 6. Logout
    res = client.get("/logout", follow_redirects=True)
    assert res.status_code == 200
    assert b"Login to BP-Net" in res.data
