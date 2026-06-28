"""
=============================================================
DevAlpha Technologies - Python Internship | Task 2 (Easy)
=============================================================
Project  : Student Grade Tracker
Author   : Intern @ DevAlpha Technologies
Purpose  : Handle student grade data using CSV/JSON files,
           compute GPA, generate reports, and manage records.
=============================================================
"""

import os
import csv
import json
import shutil
import datetime
from pathlib import Path


# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_DIR   = BASE_DIR / "data"
REPORT_DIR = BASE_DIR / "reports"
BACKUP_DIR = BASE_DIR / "backups"

STUDENTS_FILE = DATA_DIR / "students.json"
GRADES_FILE   = DATA_DIR / "grades.csv"

GRADE_SCALE = {
    "A+" : 4.0, "A" : 4.0, "A-" : 3.7,
    "B+" : 3.3, "B" : 3.0, "B-" : 2.7,
    "C+" : 2.3, "C" : 2.0, "C-" : 1.7,
    "D+" : 1.3, "D" : 1.0, "F"  : 0.0,
}

COLORS = {
    "header" : "\033[95m",
    "blue"   : "\033[94m",
    "cyan"   : "\033[96m",
    "green"  : "\033[92m",
    "yellow" : "\033[93m",
    "red"    : "\033[91m",
    "bold"   : "\033[1m",
    "end"    : "\033[0m",
}

def c(color: str, text: str) -> str:
    return f"{COLORS.get(color, '')}{text}{COLORS['end']}"


# ─────────────────────────────────────────────
# Utilities
# ─────────────────────────────────────────────
def ensure_dirs():
    for d in [DATA_DIR, REPORT_DIR, BACKUP_DIR]:
        d.mkdir(parents=True, exist_ok=True)

def init_grades_csv():
    if not GRADES_FILE.exists():
        with open(GRADES_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["student_id", "name", "subject", "marks",
                             "max_marks", "grade", "semester", "date"])

def load_students() -> dict:
    if STUDENTS_FILE.exists():
        with open(STUDENTS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_students(data: dict):
    with open(STUDENTS_FILE, "w") as f:
        json.dump(data, f, indent=2)

def read_all_grades() -> list:
    if not GRADES_FILE.exists():
        return []
    with open(GRADES_FILE, "r") as f:
        return list(csv.DictReader(f))

def append_grade(row: dict):
    with open(GRADES_FILE, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["student_id", "name", "subject",
                                                "marks", "max_marks", "grade",
                                                "semester", "date"])
        writer.writerow(row)

def percentage_to_grade(pct: float) -> str:
    if pct >= 97: return "A+"
    elif pct >= 93: return "A"
    elif pct >= 90: return "A-"
    elif pct >= 87: return "B+"
    elif pct >= 83: return "B"
    elif pct >= 80: return "B-"
    elif pct >= 77: return "C+"
    elif pct >= 73: return "C"
    elif pct >= 70: return "C-"
    elif pct >= 67: return "D+"
    elif pct >= 60: return "D"
    else:           return "F"

def gpa_color(gpa: float) -> str:
    if gpa >= 3.7: return "green"
    elif gpa >= 2.7: return "yellow"
    else: return "red"


# ─────────────────────────────────────────────
# Feature: Add Student
# ─────────────────────────────────────────────
def add_student():
    print(c("cyan", "\n➕ Add New Student"))
    students = load_students()

    sid  = input(c("bold", "  Student ID   : ")).strip().upper()
    if not sid:
        print(c("red", "  ID cannot be empty.")); return

    name = input(c("bold", "  Full Name     : ")).strip().title()
    dept = input(c("bold", "  Department    : ")).strip().title()
    sem  = input(c("bold", "  Semester      : ")).strip()

    if sid in students:
        print(c("yellow", f"  ⚠️  Student {sid} already exists. Updating info."))

    students[sid] = {
        "name"      : name,
        "department": dept,
        "semester"  : sem,
        "enrolled"  : datetime.date.today().isoformat(),
    }
    save_students(students)
    print(c("green", f"\n  ✅ Student {name} (ID: {sid}) saved!"))


# ─────────────────────────────────────────────
# Feature: Add Grade
# ─────────────────────────────────────────────
def add_grade():
    print(c("cyan", "\n📝 Add Grade Entry"))
    students = load_students()

    if not students:
        print(c("red", "  No students found. Add a student first.")); return

    # List students
    for sid, info in students.items():
        print(f"    {c('bold', sid)} — {info['name']} ({info['department']})")

    sid = input(c("bold", "\n  Enter Student ID: ")).strip().upper()
    if sid not in students:
        print(c("red", f"  Student {sid} not found.")); return

    subject = input(c("bold", "  Subject Name  : ")).strip().title()

    try:
        marks     = float(input(c("bold", "  Marks Obtained : ")))
        max_marks = float(input(c("bold", "  Maximum Marks  : ")))
    except ValueError:
        print(c("red", "  Invalid marks.")); return

    if max_marks <= 0:
        print(c("red", "  Max marks must be > 0.")); return

    pct   = (marks / max_marks) * 100
    grade = percentage_to_grade(pct)
    sem   = students[sid]["semester"]

    row = {
        "student_id": sid,
        "name"      : students[sid]["name"],
        "subject"   : subject,
        "marks"     : marks,
        "max_marks" : max_marks,
        "grade"     : grade,
        "semester"  : sem,
        "date"      : datetime.date.today().isoformat(),
    }
    append_grade(row)

    gp = GRADE_SCALE.get(grade, 0.0)
    print(c("green",
        f"\n  ✅ Grade added → {subject}: {marks}/{max_marks} "
        f"({pct:.1f}%) = {grade} (GP: {gp})"))


# ─────────────────────────────────────────────
# Feature: View Student Report
# ─────────────────────────────────────────────
def view_student_report():
    print(c("cyan", "\n📊 Student Grade Report"))
    students = load_students()
    grades   = read_all_grades()

    if not students:
        print(c("red", "  No students found.")); return

    for sid, info in students.items():
        print(f"    {c('bold', sid)} — {info['name']}")

    sid = input(c("bold", "\n  Enter Student ID: ")).strip().upper()
    if sid not in students:
        print(c("red", f"  Student {sid} not found.")); return

    student   = students[sid]
    my_grades = [g for g in grades if g["student_id"] == sid]

    print(c("header", f"\n{'═'*58}"))
    print(c("header", f"  GRADE REPORT — {student['name']} ({sid})"))
    print(c("cyan",   f"  Dept: {student['department']}  |  Sem: {student['semester']}"))
    print(c("header", f"{'═'*58}"))

    if not my_grades:
        print(c("yellow", "  No grades recorded yet.")); return

    total_gp   = 0.0
    total_cnt  = 0
    print(f"\n  {'Subject':<20} {'Marks':>8} {'Max':>6} {'%':>6}  {'Grade':>5}  {'GP':>4}")
    print(c("cyan", f"  {'─'*55}"))

    for g in my_grades:
        marks     = float(g["marks"])
        max_marks = float(g["max_marks"])
        pct       = (marks / max_marks) * 100 if max_marks else 0
        gp        = GRADE_SCALE.get(g["grade"], 0.0)
        total_gp += gp
        total_cnt += 1

        grade_col = "green" if gp >= 3.0 else ("yellow" if gp >= 2.0 else "red")
        print(
            f"  {g['subject']:<20} {marks:>8.1f} {max_marks:>6.0f} "
            f"{pct:>5.1f}%  {c(grade_col, g['grade']):>12}  {gp:>4.1f}"
        )

    gpa = total_gp / total_cnt if total_cnt else 0.0
    print(c("cyan",   f"\n  {'─'*55}"))
    gpa_col = gpa_color(gpa)
    print(c("bold",   f"  📐 GPA  : {c(gpa_col, f'{gpa:.2f}')}"))
    print(c("bold",   f"  📚 Subjects: {total_cnt}"))

    standing = ("Dean's List 🏆" if gpa >= 3.7 else
                "Good Standing 👍" if gpa >= 2.0 else "Academic Probation ⚠️")
    print(c("bold",   f"  🎓 Status : {standing}"))
    print(c("header", f"{'═'*58}\n"))


# ─────────────────────────────────────────────
# Feature: Class Summary
# ─────────────────────────────────────────────
def class_summary():
    print(c("cyan", "\n🏫 Class-wide Summary"))
    grades   = read_all_grades()
    students = load_students()

    if not grades:
        print(c("yellow", "  No grade data available.")); return

    # Compute per-student GPA
    student_gpas = {}
    for g in grades:
        sid = g["student_id"]
        gp  = GRADE_SCALE.get(g["grade"], 0.0)
        student_gpas.setdefault(sid, []).append(gp)

    print(c("header", f"\n{'═'*52}"))
    print(c("header",   "  CLASS PERFORMANCE SUMMARY"))
    print(c("header", f"{'═'*52}"))
    print(f"  {'Name':<22} {'ID':>6}  {'GPA':>5}  {'Status'}  ")
    print(c("cyan", f"  {'─'*50}"))

    class_gpas = []
    for sid, gps in sorted(student_gpas.items()):
        gpa     = sum(gps) / len(gps)
        name    = students.get(sid, {}).get("name", "Unknown")
        gpa_col = gpa_color(gpa)
        status  = "🏆" if gpa >= 3.7 else ("👍" if gpa >= 2.0 else "⚠️")
        print(f"  {name:<22} {sid:>6}  {c(gpa_col, f'{gpa:.2f}'):>12}  {status}")
        class_gpas.append(gpa)

    avg = sum(class_gpas) / len(class_gpas) if class_gpas else 0
    print(c("cyan",  f"\n  {'─'*50}"))
    print(c("bold",  f"  Class Average GPA : {avg:.2f}"))
    print(c("bold",  f"  Total Students    : {len(class_gpas)}"))
    print(c("header", f"{'═'*52}\n"))


# ─────────────────────────────────────────────
# Feature: Export Report to CSV
# ─────────────────────────────────────────────
def export_report():
    grades   = read_all_grades()
    students = load_students()

    if not grades:
        print(c("yellow", "\n  No data to export.")); return

    today    = datetime.date.today().isoformat()
    out_file = REPORT_DIR / f"grade_report_{today}.csv"

    with open(out_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Student ID", "Name", "Department", "Subject",
                         "Marks", "Max Marks", "Percentage", "Grade", "GPA Points", "Semester"])
        for g in grades:
            marks     = float(g["marks"])
            max_marks = float(g["max_marks"])
            pct       = round((marks / max_marks) * 100, 2) if max_marks else 0
            gp        = GRADE_SCALE.get(g["grade"], 0.0)
            dept      = students.get(g["student_id"], {}).get("department", "N/A")
            writer.writerow([g["student_id"], g["name"], dept, g["subject"],
                             marks, max_marks, pct, g["grade"], gp, g["semester"]])

    print(c("green", f"\n  ✅ Report exported → {out_file}"))


# ─────────────────────────────────────────────
# Feature: Backup Data
# ─────────────────────────────────────────────
def backup_data():
    today = datetime.date.today().isoformat()
    backed = []

    for src in [STUDENTS_FILE, GRADES_FILE]:
        if src.exists():
            dst = BACKUP_DIR / f"{src.stem}_{today}{src.suffix}"
            shutil.copy2(src, dst)
            backed.append(dst.name)

    if backed:
        print(c("green", f"\n  ✅ Backup created: {', '.join(backed)}"))
    else:
        print(c("yellow", "\n  No data files found to backup."))


# ─────────────────────────────────────────────
# Feature: List All Students
# ─────────────────────────────────────────────
def list_students():
    students = load_students()
    if not students:
        print(c("yellow", "\n  No students registered yet.")); return

    print(c("header", f"\n{'═'*52}"))
    print(c("header",   "  REGISTERED STUDENTS"))
    print(c("header", f"{'═'*52}"))
    print(f"  {'ID':<10} {'Name':<20} {'Dept':<18} {'Sem'}")
    print(c("cyan", f"  {'─'*50}"))

    for sid, info in students.items():
        print(f"  {sid:<10} {info['name']:<20} {info['department']:<18} {info['semester']}")

    print(c("header", f"{'═'*52}"))
    print(c("bold",   f"  Total: {len(students)} student(s)\n"))


# ─────────────────────────────────────────────
# Main Menu
# ─────────────────────────────────────────────
def main():
    ensure_dirs()
    init_grades_csv()

    print(c("header", """
╔═══════════════════════════════════════════════╗
║   DevAlpha Technologies — Task 2 (Easy)       ║
║   📊 Student Grade Tracker                   ║
╚═══════════════════════════════════════════════╝"""))

    menu = {
        "1": ("➕ Add Student",              add_student),
        "2": ("📝 Add Grade Entry",          add_grade),
        "3": ("👥 List All Students",        list_students),
        "4": ("📋 View Student Report",      view_student_report),
        "5": ("🏫 Class Summary",            class_summary),
        "6": ("📤 Export Report to CSV",     export_report),
        "7": ("💾 Backup Data",              backup_data),
        "0": ("🚪 Exit",                     None),
    }

    while True:
        print(c("bold", "\n  ── Main Menu ──"))
        for key, (label, _) in menu.items():
            print(f"  [{key}] {label}")

        choice = input(c("cyan", "\n  Enter option: ")).strip()

        if choice == "0":
            print(c("green", "\n  Goodbye! Keep tracking those grades! 📚\n"))
            break
        elif choice in menu:
            _, fn = menu[choice]
            fn()
        else:
            print(c("red", "  Invalid option. Try again."))


if __name__ == "__main__":
    main()
