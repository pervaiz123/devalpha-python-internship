"""
=============================================================
DevAlpha Technologies - Python Internship | Task 3 (Intermediate)
=============================================================
Project  : Student Study Timer (Pomodoro App)
Author   : Intern @ DevAlpha Technologies
Purpose  : A feature-rich Pomodoro study timer with session
           analytics, streak tracking, and goal management.
=============================================================
"""

import os
import json
import csv
import time
import datetime
import threading
import sys
from pathlib import Path


# ─────────────────────────────────────────────
# Configuration
# ─────────────────────────────────────────────
BASE_DIR  = Path(__file__).parent
DATA_DIR  = BASE_DIR / "data"
LOGS_DIR  = BASE_DIR / "logs"

CONFIG_FILE  = DATA_DIR / "config.json"
SESSIONS_FILE = LOGS_DIR / "sessions.csv"
STATS_FILE   = DATA_DIR / "stats.json"

DEFAULT_CONFIG = {
    "work_minutes"       : 25,
    "short_break_minutes": 5,
    "long_break_minutes" : 15,
    "sessions_before_long": 4,
    "daily_goal_sessions": 8,
    "username"           : "Student",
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
    for d in [DATA_DIR, LOGS_DIR]:
        d.mkdir(parents=True, exist_ok=True)

def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            cfg = json.load(f)
            # Fill missing keys with defaults
            for k, v in DEFAULT_CONFIG.items():
                cfg.setdefault(k, v)
            return cfg
    return DEFAULT_CONFIG.copy()

def save_config(cfg: dict):
    with open(CONFIG_FILE, "w") as f:
        json.dump(cfg, f, indent=2)

def load_stats() -> dict:
    if STATS_FILE.exists():
        with open(STATS_FILE) as f:
            return json.load(f)
    return {
        "total_sessions": 0,
        "total_minutes" : 0,
        "streak_days"   : 0,
        "last_session_date": "",
        "daily_sessions": {},
        "subject_minutes": {},
    }

def save_stats(stats: dict):
    with open(STATS_FILE, "w") as f:
        json.dump(stats, f, indent=2)

def init_sessions_csv():
    if not SESSIONS_FILE.exists():
        with open(SESSIONS_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "time", "subject", "type",
                             "duration_min", "completed"])

def log_session_csv(subject: str, session_type: str,
                    duration_min: int, completed: bool):
    now = datetime.datetime.now()
    with open(SESSIONS_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M"),
            subject,
            session_type,
            duration_min,
            "yes" if completed else "no",
        ])

def update_stats(subject: str, duration_min: int, completed: bool):
    stats = load_stats()
    today = datetime.date.today().isoformat()

    if completed:
        stats["total_sessions"] += 1
        stats["total_minutes"]  += duration_min

        # Subject tracking
        stats["subject_minutes"].setdefault(subject, 0)
        stats["subject_minutes"][subject] += duration_min

        # Daily sessions
        stats["daily_sessions"].setdefault(today, 0)
        stats["daily_sessions"][today] += 1

        # Streak calculation
        if stats["last_session_date"] == today:
            pass  # Already counted today
        else:
            yesterday = (datetime.date.today() -
                        datetime.timedelta(days=1)).isoformat()
            if stats["last_session_date"] == yesterday:
                stats["streak_days"] += 1
            elif stats["last_session_date"] != today:
                stats["streak_days"] = 1
            stats["last_session_date"] = today

    save_stats(stats)
    return stats


# ─────────────────────────────────────────────
# Timer Engine
# ─────────────────────────────────────────────
class StudyTimer:
    """Core countdown timer with live display."""

    def __init__(self):
        self.running   = False
        self.paused    = False
        self.remaining = 0
        self._thread   = None

    def _countdown(self, seconds: int, label: str,
                   on_complete=None):
        self.running   = True
        self.remaining = seconds

        while self.remaining > 0 and self.running:
            if not self.paused:
                mins, secs = divmod(self.remaining, 60)
                bar_done   = int((seconds - self.remaining) / seconds * 20)
                bar        = "█" * bar_done + "░" * (20 - bar_done)
                pct        = int((seconds - self.remaining) / seconds * 100)

                sys.stdout.write(
                    f"\r  {c('bold', label)} "
                    f"[{c('cyan', bar)}] "
                    f"{c('yellow', f'{mins:02d}:{secs:02d}')} "
                    f"{pct}% "
                    f"{'⏸ PAUSED' if self.paused else '    '}"
                )
                sys.stdout.flush()
                time.sleep(1)
                self.remaining -= 1
            else:
                sys.stdout.write(f"\r  {c('yellow', '⏸  Paused — press Enter to resume...')}  ")
                sys.stdout.flush()
                time.sleep(0.5)

        if self.running:
            sys.stdout.write("\r" + " " * 70 + "\r")
            sys.stdout.flush()
            if on_complete:
                on_complete()

        self.running = False

    def start(self, seconds: int, label: str, on_complete=None):
        self._thread = threading.Thread(
            target=self._countdown,
            args=(seconds, label, on_complete),
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        self.running = False

    def toggle_pause(self):
        self.paused = not self.paused

    def wait(self):
        if self._thread:
            self._thread.join()


# ─────────────────────────────────────────────
# Feature: Run Pomodoro Session
# ─────────────────────────────────────────────
def run_pomodoro():
    cfg   = load_config()
    stats = load_stats()
    today = datetime.date.today().isoformat()

    today_count = stats["daily_sessions"].get(today, 0)
    goal        = cfg["daily_goal_sessions"]

    print(c("header", f"\n{'═'*54}"))
    print(c("bold",   f"  🍅 Pomodoro Session — {cfg['username']}"))
    print(c("cyan",   f"  Today: {today_count}/{goal} sessions done"))
    print(c("header", f"{'═'*54}"))

    subject = input(c("bold", "\n  Subject to study: ")).strip().title()
    if not subject:
        subject = "General Study"

    work_sec        = cfg["work_minutes"] * 60
    short_break_sec = cfg["short_break_minutes"] * 60
    long_break_sec  = cfg["long_break_minutes"] * 60
    sessions_done   = 0

    timer = StudyTimer()

    print(c("green", f"\n  Starting Pomodoro for: {c('bold', subject)}"))
    print(c("yellow", "  Controls: [Enter] = Pause/Resume  |  [Ctrl+C] = Stop\n"))

    try:
        while True:
            sessions_done += 1
            print(c("cyan", f"\n  ─── Pomodoro #{sessions_done} ───"))
            print(c("yellow", f"  ⏱  Work: {cfg['work_minutes']} min"))

            completed = [False]

            def on_work_done():
                completed[0] = True
                print(c("green", "\n  ✅ Work session complete! Great job!"))
                # Beep simulation (print bell)
                print("\a", end="", flush=True)

            timer.start(work_sec, f"🍅 Work [{subject}]", on_work_done)

            # Allow pause via Enter key
            while timer.running:
                try:
                    # Non-blocking input check
                    input()
                    timer.toggle_pause()
                except EOFError:
                    time.sleep(0.1)

            timer.wait()

            # Log this session
            log_session_csv(subject, "work", cfg["work_minutes"], completed[0])
            update_stats(subject, cfg["work_minutes"], completed[0])

            if not completed[0]:
                print(c("yellow", "\n  Session interrupted."))
                break

            # Break type
            if sessions_done % cfg["sessions_before_long"] == 0:
                break_sec   = long_break_sec
                break_label = f"☕ Long Break"
                print(c("header",
                    f"\n  🏆 {cfg['sessions_before_long']} sessions done! "
                    f"Take a long break ({cfg['long_break_minutes']} min)"))
            else:
                break_sec   = short_break_sec
                break_label = f"🌿 Short Break"
                print(c("cyan",
                    f"\n  Take a short break ({cfg['short_break_minutes']} min)"))

            def on_break_done():
                print(c("green", "\n  ✅ Break over! Ready for next session."))

            timer.start(break_sec, break_label, on_break_done)
            while timer.running:
                try:
                    input()
                    timer.toggle_pause()
                except EOFError:
                    time.sleep(0.1)

            timer.wait()

            cont = input(c("bold",
                "\n  Continue with another Pomodoro? (y/n) [y]: ")).strip().lower()
            if cont == "n":
                break

    except KeyboardInterrupt:
        timer.stop()
        print(c("yellow", "\n\n  ⏹  Session stopped by user."))

    # Summary
    stats = load_stats()
    today_count = stats["daily_sessions"].get(today, 0)
    print(c("header", f"\n{'─'*50}"))
    print(c("bold",   f"  📊 Session Summary"))
    print(c("cyan",   f"  Subject       : {subject}"))
    print(c("cyan",   f"  Pomodoros done: {sessions_done}"))
    print(c("cyan",   f"  Today total   : {today_count}/{goal} sessions"))
    print(c("green",  f"  🔥 Streak      : {stats['streak_days']} day(s)"))
    print(c("header", f"{'─'*50}\n"))


# ─────────────────────────────────────────────
# Feature: Analytics Dashboard
# ─────────────────────────────────────────────
def analytics():
    stats = load_stats()

    if stats["total_sessions"] == 0:
        print(c("yellow", "\n  No session data yet. Complete a Pomodoro first!"))
        return

    print(c("header", f"\n{'═'*54}"))
    print(c("bold",   "  📈 ANALYTICS DASHBOARD"))
    print(c("header", f"{'═'*54}"))

    total_hrs = stats["total_minutes"] / 60
    print(c("cyan",   f"\n  🍅 Total Pomodoros  : {stats['total_sessions']}"))
    print(c("cyan",   f"  ⏱  Total Study Time : {stats['total_minutes']} min ({total_hrs:.1f} hrs)"))
    print(c("green",  f"  🔥 Current Streak   : {stats['streak_days']} day(s)"))

    # Subject breakdown
    if stats["subject_minutes"]:
        print(c("bold", "\n  📚 Time by Subject:"))
        sorted_subs = sorted(stats["subject_minutes"].items(),
                             key=lambda x: x[1], reverse=True)
        max_mins = sorted_subs[0][1] if sorted_subs else 1

        for subj, mins in sorted_subs:
            bar_len = int((mins / max_mins) * 25)
            bar     = "█" * bar_len
            hrs     = mins / 60
            print(f"  {subj:<22} {c('cyan', bar):<35} {mins} min ({hrs:.1f}h)")

    # Last 7 days
    today = datetime.date.today()
    print(c("bold", "\n  📅 Last 7 Days Activity:"))

    for i in range(6, -1, -1):
        day     = today - datetime.timedelta(days=i)
        day_key = day.isoformat()
        count   = stats["daily_sessions"].get(day_key, 0)
        bar     = "🍅" * count if count else "·"
        label   = "Today" if i == 0 else day.strftime("%a %d")
        print(f"  {label:<10} {bar}  ({count} sessions)")

    print(c("header", f"\n{'═'*54}\n"))


# ─────────────────────────────────────────────
# Feature: Settings / Configuration
# ─────────────────────────────────────────────
def configure():
    cfg = load_config()
    print(c("cyan", "\n⚙️  Timer Configuration"))
    print(c("yellow", "  Press Enter to keep current value.\n"))

    fields = [
        ("username",              "Your name",                  str),
        ("work_minutes",          "Work session (minutes)",      int),
        ("short_break_minutes",   "Short break (minutes)",       int),
        ("long_break_minutes",    "Long break (minutes)",        int),
        ("sessions_before_long",  "Sessions before long break",  int),
        ("daily_goal_sessions",   "Daily session goal",          int),
    ]

    for key, label, dtype in fields:
        current = cfg.get(key, DEFAULT_CONFIG[key])
        val = input(f"  {label} [{c('yellow', str(current))}]: ").strip()
        if val:
            try:
                cfg[key] = dtype(val)
            except ValueError:
                print(c("red", f"  Invalid input for {label}, keeping {current}."))

    save_config(cfg)
    print(c("green", "\n  ✅ Settings saved!"))


# ─────────────────────────────────────────────
# Feature: View Session History
# ─────────────────────────────────────────────
def session_history():
    if not SESSIONS_FILE.exists():
        print(c("yellow", "\n  No session history yet.")); return

    with open(SESSIONS_FILE) as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print(c("yellow", "\n  No sessions logged.")); return

    recent = rows[-15:]  # Last 15 sessions
    print(c("header", f"\n{'═'*60}"))
    print(c("bold",   "  📜 SESSION HISTORY (Last 15)"))
    print(c("header", f"{'═'*60}"))
    print(f"  {'Date':<12} {'Time':<7} {'Subject':<20} {'Type':<10} {'Min':>4} {'✓'}")
    print(c("cyan", f"  {'─'*56}"))

    for row in recent:
        done = c("green", "✅") if row.get("completed") == "yes" else c("red", "❌")
        print(
            f"  {row['date']:<12} {row['time']:<7} "
            f"{row['subject']:<20} {row['type']:<10} "
            f"{row['duration_min']:>4}  {done}"
        )

    print(c("header", f"{'═'*60}\n"))


# ─────────────────────────────────────────────
# Main Menu
# ─────────────────────────────────────────────
def main():
    ensure_dirs()
    init_sessions_csv()

    cfg = load_config()

    print(c("header", f"""
╔═══════════════════════════════════════════════╗
║   DevAlpha Technologies — Task 3 (Intermediate)║
║   🍅 Study Timer App — {cfg['username']:<22}║
╚═══════════════════════════════════════════════╝"""))

    menu = {
        "1": ("🍅 Start Pomodoro Session",  run_pomodoro),
        "2": ("📈 Analytics Dashboard",     analytics),
        "3": ("📜 Session History",         session_history),
        "4": ("⚙️  Configure Timer",        configure),
        "0": ("🚪 Exit",                    None),
    }

    while True:
        print(c("bold", "\n  ── Main Menu ──"))
        for key, (label, _) in menu.items():
            print(f"  [{key}] {label}")

        choice = input(c("cyan", "\n  Enter option: ")).strip()

        if choice == "0":
            print(c("green", "\n  Keep studying! 🎓 Goodbye!\n"))
            break
        elif choice in menu:
            _, fn = menu[choice]
            fn()
        else:
            print(c("red", "  Invalid option. Try again."))


if __name__ == "__main__":
    main()
