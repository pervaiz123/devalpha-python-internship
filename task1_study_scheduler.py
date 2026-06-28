"""
=============================================================
DevAlpha Technologies - Python Internship | Task 1 (Easy)
=============================================================
Project  : Automated Study Scheduler
Author   : Intern @ DevAlpha Technologies
Purpose  : Automate daily study planning, session logging,
           and progress reporting using Python.
=============================================================
"""

import os
import json
import csv
import random
import datetime
from pathlib import Path


# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent
DATA_DIR   = BASE_DIR / "data"
LOGS_DIR   = BASE_DIR / "logs"
REPORT_DIR = BASE_DIR / "reports"

SUBJECTS_FILE = DATA_DIR / "subjects.json"
SCHEDULE_FILE = DATA_DIR / "schedule.json"
LOG_FILE      = LOGS_DIR / "sessions.csv"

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
    """Wrap text in ANSI color codes."""
    return f"{COLORS.get(color, '')}{text}{COLORS['end']}"


# ─────────────────────────────────────────────
# Data Helpers
# ─────────────────────────────────────────────
def ensure_dirs():
    for d in [DATA_DIR, LOGS_DIR, REPORT_DIR]:
        d.mkdir(parents=True, exist_ok=True)

def load_json(path: Path, default):
    if path.exists():
        with open(path, "r") as f:
            return json.load(f)
    return default

def save_json(path: Path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def init_log():
    if not LOG_FILE.exists():
        with open(LOG_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "subject", "duration_min", "status", "notes"])

def append_log(date: str, subject: str, duration: int, status: str, notes: str = ""):
    with open(LOG_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([date, subject, duration, status, notes])

def read_log() -> list:
    if not LOG_FILE.exists():
        return []
    with open(LOG_FILE, "r") as f:
        reader = csv.DictReader(f)
        return list(reader)


# ─────────────────────────────────────────────
# Core Features
# ─────────────────────────────────────────────
def setup_subjects():
    """Interactively add study subjects with priorities and weekly targets."""
    print(c("cyan", "\n📚 Subject Setup"))
    print(c("yellow", "Enter your subjects. Type 'done' when finished.\n"))

    subjects = load_json(SUBJECTS_FILE, {})

    while True:
        name = input(c("bold", "Subject name (or 'done'): ")).strip()
        if name.lower() == "done":
            break
        if not name:
            continue

        try:
            priority = int(input(f"  Priority for {name} (1=High, 2=Medium, 3=Low): ").strip())
            weekly_hours = float(input(f"  Weekly target hours for {name}: ").strip())
        except ValueError:
            print(c("red", "  Invalid input. Using defaults (priority=2, 2hrs/week)."))
            priority, weekly_hours = 2, 2.0

        subjects[name] = {
            "priority"    : max(1, min(3, priority)),
            "weekly_hours": weekly_hours,
            "color_tag"   : random.choice(["🟦", "🟥", "🟩", "🟨", "🟪"]),
        }
        print(c("green", f"  ✅ {name} added!\n"))

    save_json(SUBJECTS_FILE, subjects)
    print(c("green", f"\n✅ {len(subjects)} subject(s) saved."))
    return subjects


def generate_schedule(days: int = 7):
    """Auto-generate a study schedule for the next N days."""
    subjects = load_json(SUBJECTS_FILE, {})
    if not subjects:
        print(c("red", "\n⚠️  No subjects found. Please set up subjects first."))
        return

    today    = datetime.date.today()
    schedule = {}

    # Sort by priority (1 = highest)
    sorted_subs = sorted(subjects.items(), key=lambda x: x[1]["priority"])

    for i in range(days):
        day       = today + datetime.timedelta(days=i)
        day_key   = day.strftime("%Y-%m-%d")
        day_slots = []

        for idx, (subj, info) in enumerate(sorted_subs):
            # Distribute minutes across the week; daily allocation
            daily_min = int((info["weekly_hours"] * 60) / 7)
            daily_min = max(25, min(daily_min, 120))  # clamp between 25–120 min

            # Stagger start times: 8 AM + slot index * (duration + 15 min break)
            start_hour = 8 + idx * 2
            if start_hour > 20:
                start_hour = 8

            day_slots.append({
                "subject"     : subj,
                "start"       : f"{start_hour:02d}:00",
                "duration_min": daily_min,
                "tag"         : info["color_tag"],
                "priority"    : info["priority"],
                "status"      : "pending",
            })

        schedule[day_key] = day_slots

    save_json(SCHEDULE_FILE, schedule)
    print(c("green", f"\n✅ Schedule generated for {days} days starting {today}."))
    return schedule


def view_todays_schedule():
    """Display today's study plan in a formatted table."""
    schedule = load_json(SCHEDULE_FILE, {})
    today    = datetime.date.today().strftime("%Y-%m-%d")
    slots    = schedule.get(today, [])

    print(c("header", f"\n{'─'*54}"))
    print(c("header", f"  📅 Study Schedule for {today}"))
    print(c("header", f"{'─'*54}"))

    if not slots:
        print(c("yellow", "  No sessions scheduled for today."))
        print(c("cyan",   "  Run option [2] to generate a schedule first."))
        return

    total = 0
    for i, slot in enumerate(slots, 1):
        prio_label = {1: c("red","HIGH"), 2: c("yellow","MED"), 3: c("green","LOW")}
        print(
            f"  {c('bold', str(i)+'.')} {slot['tag']} {c('cyan', slot['subject']):<30}"
            f"  ⏰ {slot['start']}  ⏱ {slot['duration_min']} min"
            f"  [{prio_label.get(slot['priority'], 'MED')}]"
            f"  {'✅' if slot['status'] == 'done' else '⬜'}"
        )
        total += slot["duration_min"]

    print(c("header", f"{'─'*54}"))
    print(c("bold",   f"  📊 Total planned: {total} min ({total/60:.1f} hrs)"))
    print(c("header", f"{'─'*54}\n"))


def log_session():
    """Log a completed study session."""
    subjects = load_json(SUBJECTS_FILE, {})
    if not subjects:
        print(c("red", "\n⚠️  No subjects found. Add subjects first."))
        return

    print(c("cyan", "\n📝 Log Study Session"))
    sub_list = list(subjects.keys())

    for i, s in enumerate(sub_list, 1):
        print(f"  {i}. {subjects[s]['color_tag']} {s}")

    try:
        choice = int(input(c("bold", "\nSelect subject number: "))) - 1
        subject = sub_list[choice]
    except (ValueError, IndexError):
        print(c("red", "Invalid choice."))
        return

    try:
        duration = int(input(f"  Duration studied (minutes): "))
    except ValueError:
        print(c("red", "Invalid duration."))
        return

    status = input("  Status (done/partial/skipped) [done]: ").strip() or "done"
    notes  = input("  Notes (optional): ").strip()
    date   = datetime.date.today().strftime("%Y-%m-%d")

    append_log(date, subject, duration, status, notes)

    # Mark in schedule if pending
    schedule = load_json(SCHEDULE_FILE, {})
    if date in schedule:
        for slot in schedule[date]:
            if slot["subject"] == subject and slot["status"] == "pending":
                slot["status"] = "done"
                break
        save_json(SCHEDULE_FILE, schedule)

    print(c("green", f"\n✅ Session logged: {subject} — {duration} min [{status}]"))


def generate_report():
    """Generate a weekly progress report."""
    logs = read_log()
    if not logs:
        print(c("yellow", "\n⚠️  No session logs found yet."))
        return

    today   = datetime.date.today()
    week_ago = today - datetime.timedelta(days=7)

    weekly = [r for r in logs
              if datetime.date.fromisoformat(r["date"]) >= week_ago]

    # Aggregate by subject
    summary = {}
    for row in weekly:
        subj = row["subject"]
        mins = int(row.get("duration_min", 0))
        summary.setdefault(subj, {"total_min": 0, "sessions": 0, "done": 0})
        summary[subj]["total_min"] += mins
        summary[subj]["sessions"]  += 1
        if row.get("status") == "done":
            summary[subj]["done"] += 1

    # Print report
    report_lines = []
    report_lines.append("=" * 54)
    report_lines.append(f"  DevAlpha Technologies | Study Scheduler Report")
    report_lines.append(f"  Week of: {week_ago} → {today}")
    report_lines.append("=" * 54)

    total_mins = 0
    for subj, data in summary.items():
        hrs = data["total_min"] / 60
        pct = (data["done"] / data["sessions"] * 100) if data["sessions"] else 0
        line = (f"  📘 {subj:<22} {data['total_min']:>4} min ({hrs:.1f}h)"
                f"  | Sessions: {data['sessions']}  ✅ {pct:.0f}%")
        report_lines.append(line)
        total_mins += data["total_min"]

    report_lines.append("-" * 54)
    report_lines.append(f"  TOTAL STUDY TIME : {total_mins} min ({total_mins/60:.1f} hrs)")
    report_lines.append("=" * 54)

    report_text = "\n".join(report_lines)
    print(c("cyan", "\n" + report_text))

    # Save to file
    fname = REPORT_DIR / f"report_{today}.txt"
    with open(fname, "w") as f:
        f.write(report_text + "\n")
    print(c("green", f"\n📄 Report saved → {fname}"))


def send_reminder():
    """Print a motivational reminder for today's sessions."""
    quotes = [
        "🔥 'The secret of getting ahead is getting started.' — Mark Twain",
        "💡 'An investment in knowledge pays the best interest.' — Ben Franklin",
        "📖 'Education is the passport to the future.' — Malcolm X",
        "🚀 'Push yourself, because no one else is going to do it for you.'",
        "🎯 'Small steps every day lead to big achievements.'",
    ]
    schedule = load_json(SCHEDULE_FILE, {})
    today    = datetime.date.today().strftime("%Y-%m-%d")
    pending  = [s for s in schedule.get(today, []) if s["status"] == "pending"]

    print(c("header", "\n" + "─" * 50))
    print(c("bold",   "  🔔 Daily Study Reminder"))
    print(c("header", "─" * 50))
    print(c("yellow", f"\n  {random.choice(quotes)}\n"))

    if pending:
        print(c("cyan", f"  You have {len(pending)} session(s) pending today:"))
        for s in pending:
            print(c("bold", f"    • {s['tag']} {s['subject']} — {s['duration_min']} min @ {s['start']}"))
    else:
        print(c("green", "  ✅ All sessions for today are complete!"))

    print(c("header", "\n" + "─" * 50 + "\n"))


# ─────────────────────────────────────────────
# Main Menu
# ─────────────────────────────────────────────
def main():
    ensure_dirs()
    init_log()

    print(c("header", """
╔═══════════════════════════════════════════════╗
║   DevAlpha Technologies — Task 1 (Easy)       ║
║   📅 Automated Study Scheduler                ║
╚═══════════════════════════════════════════════╝"""))

    menu = {
        "1": ("⚙️  Setup Subjects",          setup_subjects),
        "2": ("📆 Generate Weekly Schedule", lambda: generate_schedule(7)),
        "3": ("📋 View Today's Schedule",    view_todays_schedule),
        "4": ("📝 Log a Session",            log_session),
        "5": ("📊 Generate Weekly Report",   generate_report),
        "6": ("🔔 Daily Reminder",           send_reminder),
        "0": ("🚪 Exit",                     None),
    }

    while True:
        print(c("bold", "\n  ── Main Menu ──"))
        for key, (label, _) in menu.items():
            print(f"  [{key}] {label}")

        choice = input(c("cyan", "\n  Enter option: ")).strip()

        if choice == "0":
            print(c("green", "\n  Goodbye! Keep studying! 🎓\n"))
            break
        elif choice in menu:
            _, fn = menu[choice]
            fn()
        else:
            print(c("red", "  Invalid option. Try again."))


if __name__ == "__main__":
    main()
