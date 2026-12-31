# BP-Net dashboard refresh notes

## Design direction

The refresh keeps BP-Net's existing offline-first Flask/Jinja architecture and deep-teal clinical identity. It uses clearer editorial hierarchy, a three-step workflow explainer, quieter panel styling, more legible form controls and a dedicated guide page. Decorative motion remains subtle and is disabled for users who request reduced motion.

## Changes in this branch

- Dashboard headline and explanatory introduction.
- Quick three-step workflow strip.
- Step labels and clearer context around optional measured BP and symptom fields.
- Responsive dashboard refinements and updated visual tokens.
- Authenticated User guide navigation and guide page.
- Expanded README with setup, usage, project layout, limitations and privacy guidance.

## Verification checklist

Run locally after pulling this branch:

```bash
pip install -r requirements.txt
pytest -v
python app.py
```

Then manually verify:
- Register, login and logout still work.
- New Check form submits with required details.
- BMI updates when height or weight changes.
- Both measured BP fields can be left blank or entered together.
- Result report and emergency messaging still render.
- History filters, trend chart and PDF download work.
- User Guide route requires login and all guide anchors work.
- Layout is usable at desktop, tablet and mobile widths.

## Health and privacy boundary

This is a UI and documentation refresh only. It does not validate or clinically certify the prediction model, BP category rules, emergency thresholds or health recommendations. Treat all machine-learning results as educational estimates only. Do not use this development app with real patient data without security, privacy, legal and clinical review.
