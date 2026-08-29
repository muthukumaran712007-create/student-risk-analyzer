# Student Academic Risk Analyzer

A beginner-friendly Flask + SQLite application that accepts student marks and attendance, calculates overall academic performance, classifies students as Low/Medium/High Risk, explains the reasons, groups/filter students by risk, and supports editable risk thresholds with automatic recalculation.

## Features
- Add, edit, delete students
- Five subject marks + attendance
- Automatic average calculation
- Low / Medium / High Risk classification
- Dynamic risk-factor explanations
- Search and filter by risk
- Editable marks and attendance thresholds
- Automatic recalculation after threshold changes
- SQLite database with sample data

## Default thresholds
- Low Risk marks: 75+
- High Risk marks: below 50
- Attendance threshold: 75%
- Between high and low marks thresholds is Medium Risk
- Attendance below the threshold raises the risk by one level

## Run on Windows
1. Install Python 3.10+.
2. Open this project folder in VS Code.
3. Open Terminal.
4. Run:
   `python -m venv venv`
5. Activate:
   `venv\Scripts\activate`
6. Install:
   `pip install -r requirements.txt`
7. Run:
   `python app.py`
8. Open http://127.0.0.1:5000 in Chrome.

The SQLite database is created automatically on first run.

## Note
This is an academic support indicator, not an automatic high-stakes decision system. Faculty should review the results before taking action.
