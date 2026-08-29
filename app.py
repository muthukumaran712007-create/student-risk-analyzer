from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3
import json
import os

app = Flask(__name__)
app.jinja_env.globals['json'] = json
app.secret_key = "student-risk-analyzer-demo-key"
DB = "database.db"

DEFAULT_SETTINGS = {"low_risk_marks": 75.0, "high_risk_marks": 50.0, "attendance_threshold": 75.0}
SUBJECTS = ["Mathematics", "Python", "Cyber Security", "Database", "Networking"]

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute("""CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id TEXT UNIQUE NOT NULL,
        student_name TEXT NOT NULL,
        marks TEXT NOT NULL,
        attendance REAL NOT NULL,
        average_marks REAL NOT NULL,
        risk_level TEXT NOT NULL,
        risk_factors TEXT NOT NULL
    )""")
    conn.execute("""CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY CHECK (id=1),
        low_risk_marks REAL NOT NULL,
        high_risk_marks REAL NOT NULL,
        attendance_threshold REAL NOT NULL
    )""")
    if conn.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0:
        conn.execute("INSERT INTO settings VALUES (1,?,?,?)",
                     (DEFAULT_SETTINGS["low_risk_marks"], DEFAULT_SETTINGS["high_risk_marks"],
                      DEFAULT_SETTINGS["attendance_threshold"]))
    if conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 0:
        sample = [
            ("ST001","Arun", [85,88,80,82,90], 92),
            ("ST002","Kumar", [65,60,68,62,70], 82),
            ("ST003","Priya", [45,48,42,50,40], 65),
            ("ST004","Divya", [78,80,76,82,75], 68),
            ("ST005","Rahul", [55,58,52,60,54], 72),
            ("ST006","Meena", [35,40,38,42,36], 88),
            ("ST007","Vijay", [72,70,75,68,74], 76),
            ("ST008","Anitha", [90,92,88,94,91], 70),
            ("ST009","Suresh", [48,55,45,50,47], 78),
            ("ST010","Lakshmi", [82,78,85,80,84], 95),
        ]
        for sid, name, marks, attendance in sample:
            avg = sum(marks)/len(marks)
            level, factors = calculate_risk(avg, attendance, DEFAULT_SETTINGS)
            conn.execute("INSERT INTO students(student_id,student_name,marks,attendance,average_marks,risk_level,risk_factors) VALUES(?,?,?,?,?,?,?)",
                         (sid,name,json.dumps(dict(zip(SUBJECTS,marks))),attendance,avg,level,json.dumps(factors)))
    conn.commit()
    conn.close()

def get_settings():
    row = get_db().execute("SELECT * FROM settings WHERE id=1").fetchone()
    return dict(row)

def calculate_risk(avg, attendance, s):
    factors = []
    if avg < s["high_risk_marks"]:
        academic = "High Risk"
        factors.append(f"Overall marks ({avg:.1f}%) are below the high-risk threshold ({s['high_risk_marks']:.1f}%).")
    elif avg < s["low_risk_marks"]:
        academic = "Medium Risk"
        factors.append(f"Overall marks ({avg:.1f}%) are below the low-risk threshold ({s['low_risk_marks']:.1f}%).")
    else:
        academic = "Low Risk"
        factors.append(f"Overall marks ({avg:.1f}%) meet the low-risk threshold ({s['low_risk_marks']:.1f}%).")

    attendance_bad = attendance < s["attendance_threshold"]
    if attendance_bad:
        factors.append(f"Attendance ({attendance:.1f}%) is below the minimum threshold ({s['attendance_threshold']:.1f}%).")
    else:
        factors.append(f"Attendance ({attendance:.1f}%) meets the minimum threshold ({s['attendance_threshold']:.1f}%).")

    # Combined classification: two risk indicators => higher risk; otherwise use academic level.
    academic_rank = {"Low Risk": 0, "Medium Risk": 1, "High Risk": 2}
    rank = academic_rank[academic]
    if attendance_bad:
        rank = min(2, rank + 1)
    level = ["Low Risk", "Medium Risk", "High Risk"][rank]

    if level == "Low Risk":
        factors.append("Academic performance and attendance are currently satisfactory.")
    elif level == "Medium Risk":
        factors.append("One or more academic/attendance indicators need attention.")
    else:
        factors.append("The student requires prompt academic attention.")
    return level, factors

def recalculate_all(conn=None):
    own = conn is None
    conn = conn or get_db()
    s = get_settings()
    rows = conn.execute("SELECT * FROM students").fetchall()
    for r in rows:
        marks = json.loads(r["marks"])
        avg = sum(marks.values()) / len(marks)
        level, factors = calculate_risk(avg, r["attendance"], s)
        conn.execute("UPDATE students SET average_marks=?, risk_level=?, risk_factors=? WHERE id=?",
                     (avg, level, json.dumps(factors), r["id"]))
    if own:
        conn.commit(); conn.close()

@app.route("/")
def index():
    conn = get_db()
    students = conn.execute("SELECT * FROM students ORDER BY student_name").fetchall()
    settings = get_settings()
    stats = {
        "total": len(students),
        "low": sum(r["risk_level"]=="Low Risk" for r in students),
        "medium": sum(r["risk_level"]=="Medium Risk" for r in students),
        "high": sum(r["risk_level"]=="High Risk" for r in students),
        "avg_marks": round(sum(r["average_marks"] for r in students)/len(students),1) if students else 0,
        "avg_attendance": round(sum(r["attendance"] for r in students)/len(students),1) if students else 0
    }
    conn.close()
    return render_template("index.html", students=students, settings=settings, stats=stats)

@app.route("/add", methods=["GET","POST"])
def add_student():
    if request.method == "POST":
        sid = request.form.get("student_id","").strip()
        name = request.form.get("student_name","").strip()
        try:
            attendance = float(request.form.get("attendance",""))
            marks = {s: float(request.form.get("mark_"+str(i),"")) for i,s in enumerate(SUBJECTS)}
            if not sid or not name: raise ValueError("Student ID and name are required.")
            if any(m < 0 or m > 100 for m in marks.values()): raise ValueError("Marks must be between 0 and 100.")
            if attendance < 0 or attendance > 100: raise ValueError("Attendance must be between 0 and 100.")
            avg = sum(marks.values()) / len(marks)
            settings = get_settings()
            level, factors = calculate_risk(avg, attendance, settings)
            conn = get_db()
            conn.execute("INSERT INTO students(student_id,student_name,marks,attendance,average_marks,risk_level,risk_factors) VALUES(?,?,?,?,?,?,?)",
                         (sid,name,json.dumps(marks),attendance,avg,level,json.dumps(factors)))
            conn.commit(); conn.close()
            flash("Student added successfully.", "success")
            return redirect(url_for("index"))
        except sqlite3.IntegrityError:
            flash("Student ID already exists.", "danger")
        except ValueError as e:
            flash(str(e), "danger")
    return render_template("add_student.html", subjects=SUBJECTS)

@app.route("/edit/<int:student_db_id>", methods=["GET","POST"])
def edit_student(student_db_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM students WHERE id=?", (student_db_id,)).fetchone()
    if not row:
        conn.close(); return "Student not found", 404
    if request.method == "POST":
        try:
            name = request.form.get("student_name","").strip()
            attendance = float(request.form.get("attendance",""))
            marks = {s: float(request.form.get("mark_"+str(i),"")) for i,s in enumerate(SUBJECTS)}
            if not name: raise ValueError("Student name is required.")
            if any(m < 0 or m > 100 for m in marks.values()): raise ValueError("Marks must be between 0 and 100.")
            if attendance < 0 or attendance > 100: raise ValueError("Attendance must be between 0 and 100.")
            avg = sum(marks.values())/len(marks)
            level, factors = calculate_risk(avg, attendance, get_settings())
            conn.execute("UPDATE students SET student_name=?,marks=?,attendance=?,average_marks=?,risk_level=?,risk_factors=? WHERE id=?",
                         (name,json.dumps(marks),attendance,avg,level,json.dumps(factors),student_db_id))
            conn.commit(); conn.close()
            flash("Student updated successfully.", "success")
            return redirect(url_for("index"))
        except ValueError as e:
            flash(str(e), "danger")
    marks = json.loads(row["marks"])
    conn.close()
    return render_template("edit_student.html", student=row, marks=marks, subjects=SUBJECTS)

@app.route("/delete/<int:student_db_id>", methods=["POST"])
def delete_student(student_db_id):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (student_db_id,))
    conn.commit(); conn.close()
    flash("Student deleted.", "success")
    return redirect(url_for("index"))

@app.route("/student/<int:student_db_id>")
def student_details(student_db_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM students WHERE id=?", (student_db_id,)).fetchone()
    conn.close()
    if not row: return "Student not found", 404
    return render_template("student_details.html", student=row, marks=json.loads(row["marks"]), factors=json.loads(row["risk_factors"]))

@app.route("/settings", methods=["POST"])
def update_settings():
    try:
        low = float(request.form["low_risk_marks"])
        high = float(request.form["high_risk_marks"])
        attendance = float(request.form["attendance_threshold"])
        if not (0 <= high < low <= 100): raise ValueError("High-risk marks must be lower than low-risk marks, and both must be between 0 and 100.")
        if not (0 <= attendance <= 100): raise ValueError("Attendance threshold must be between 0 and 100.")
        conn = get_db()
        conn.execute("UPDATE settings SET low_risk_marks=?, high_risk_marks=?, attendance_threshold=? WHERE id=1", (low,high,attendance))
        s = {"low_risk_marks":low,"high_risk_marks":high,"attendance_threshold":attendance}
        for r in conn.execute("SELECT * FROM students").fetchall():
            marks=json.loads(r["marks"]); avg=sum(marks.values())/len(marks)
            level,factors=calculate_risk(avg,r["attendance"],s)
            conn.execute("UPDATE students SET average_marks=?,risk_level=?,risk_factors=? WHERE id=?",(avg,level,json.dumps(factors),r["id"]))
        conn.commit(); conn.close()
        flash("Risk thresholds updated and all classifications recalculated.", "success")
    except (ValueError, KeyError) as e:
        flash(str(e), "danger")
    return redirect(url_for("index"))

@app.route("/api/stats")
def api_stats():
    conn=get_db()
    rows=conn.execute("SELECT risk_level, COUNT(*) c FROM students GROUP BY risk_level").fetchall()
    conn.close()
    return jsonify({r["risk_level"]:r["c"] for r in rows})

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
