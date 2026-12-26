"""Saved lessons page: resume a lesson and follow the weekly timetable (Tkinter only)."""
import json
import re
import tkinter as tk
import webbrowser
from datetime import datetime, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from ui.i18n import LESSONS

EARLY_MINUTES = 10  # the room opens this long before the lesson
LANGUAGE_CODES = ["ar", "fr", "en"]


def lesson_status(days, start, duration, now):
    """Return (state, minutes): free, soon (locked), ready (may enter) or late."""
    if not days or not start:
        return "free", 0
    hour, minute = map(int, start.split(":"))
    upcoming = []
    for offset in range(-1, 8):
        day = now + timedelta(days=offset)
        if day.weekday() not in days:
            continue
        begin = day.replace(hour=hour, minute=minute, second=0, microsecond=0)
        left = (begin - now).total_seconds() / 60
        if begin - timedelta(minutes=EARLY_MINUTES) <= now < begin + timedelta(minutes=duration):
            return ("ready", round(left)) if left > 0 else ("late", int(-left))
        if left > 0:
            upcoming.append(left)
    return "soon", round(min(upcoming))


def time_text(minutes, words):
    if minutes >= 1440:
        return f"{minutes // 1440} {words['day']}"
    if minutes >= 60:
        return f"{minutes // 60} {words['hour']} {minutes % 60} {words['minute']}"
    return f"{minutes} {words['minute']}"


def show_lessons(app):
    app.load()
    words = LESSONS[app.settings["system_language"]]
    app.header(words["title"])
    app.button(app, words["add"], lambda: show_form(app), accent=True).pack(padx=32, anchor=app.anchor)

    holder = tk.Canvas(app, bg=app.c["bg"], highlightthickness=0)
    bar = ctk.CTkScrollbar(app, command=holder.yview)
    cards = tk.Frame(holder, bg=app.c["bg"])
    window = holder.create_window(0, 0, window=cards, anchor="nw")
    cards.bind("<Configure>", lambda e: holder.config(scrollregion=holder.bbox("all")))
    holder.bind("<Configure>", lambda e: holder.itemconfig(window, width=e.width))
    holder.config(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    holder.pack(fill="both", expand=True, padx=32, pady=12)

    def refresh():
        if not cards.winfo_exists():  # the user left this page
            return
        for child in cards.winfo_children():
            child.destroy()
        lessons = app.db.get_lessons()
        if not lessons:
            picture = app.art("empty.png", 260)
            if picture:
                tk.Label(cards, image=picture, bg=app.c["bg"]).pack(pady=(30, 6))
            app.label(cards, words["empty"], 13).pack(fill="x", pady=10)
        for lesson in lessons:
            draw_card(app, cards, lesson, words)
        cards.after(30_000, refresh)

    refresh()


def draw_card(app, parent, lesson, words):
    days = json.loads(lesson["days"])
    state, minutes = lesson_status(days, lesson["start"], lesson["duration"], datetime.now())
    message = words[state].format(time=time_text(minutes, words))
    color = {"free": "#2563eb", "ready": "#16a34a", "late": "#dc2626", "soon": "#d97706"}[state]

    card = tk.Frame(parent, bg=app.c["card"], padx=18, pady=12)
    card.pack(fill="x", pady=6)
    app.label(card, f"{lesson['subject']}  •  {lesson['teacher']}", 15, True).pack(fill="x")
    when = "، ".join(words["days"][d] for d in days)
    files = json.loads(lesson["files"])
    app.label(card, f"{when} {lesson['start']}   📎 {len(files)}", 10).pack(fill="x")
    status = app.label(card, message, 12, True)
    status.config(fg=color)
    status.pack(fill="x", pady=4)

    row = tk.Frame(card, bg=app.c["card"])
    row.pack(fill="x")
    enter = app.button(row, words["resume"], lambda: open_lesson(app, lesson), accent=True)
    if state == "soon":
        enter.configure(state="disabled", text=f"🔒 {words['resume']}")
    enter.pack(side=app.side)
    app.button(row, words["history"], lambda: show_history(app, lesson, words)).pack(side=app.side, padx=6)
    app.button(row, words["files"], lambda: add_files(app, lesson)).pack(side=app.side)
    app.button(row, words["delete"], lambda: delete(app, lesson, words)).pack(side=app.side, padx=6)


def open_lesson(app, lesson):
    # Check again: the lesson may have ended since the card was drawn
    if lesson_status(json.loads(lesson["days"]), lesson["start"], lesson["duration"], datetime.now())[0] == "soon":
        return show_lessons(app)
    for key in ("username", "subject", "curriculum", "teacher_language"):
        app.db.update_setting(key, lesson[key])
    app.db.update_setting("initial_prompt", "")
    try:
        from core.server import start_classroom
        files = [f for f in json.loads(lesson["files"]) if Path(f).exists()]
        webbrowser.open(start_classroom(lesson["model"], lesson["teacher"], files))
    except Exception as e:
        messagebox.showerror("SaiA Teacher", str(e))


def show_history(app, lesson, words):
    key = app.db.lesson_key(lesson['username'], lesson['teacher'], lesson['subject'])
    lines = app.db.get_history(key, 100)
    view = ctk.CTkToplevel(app)
    view._iconbitmap_method_called = True  # keep the app icon
    view.title(f"{words['history']} - {lesson['subject']}")
    view.geometry("640x520")
    text = ctk.CTkTextbox(view, wrap="word", fg_color=app.c["bg"], text_color=app.c["fg"], font=("Segoe UI", 15))
    text.pack(fill="both", expand=True)
    # Hide the whiteboard commands, keep the conversation
    clean = [re.split(r'```|\{\s*"tool"', line)[0].strip() for line in lines]
    text.insert("1.0", "\n\n".join(c for c in clean if c and not c.startswith(("System:", "Tool result"))) or words["empty"])
    text.configure(state="disabled")


def add_files(app, lesson):
    chosen = filedialog.askopenfilenames()
    if chosen:
        files = list(dict.fromkeys(json.loads(lesson["files"]) + list(chosen)))[-5:]
        app.db.set_lesson_files(lesson["id"], json.dumps(files))
        show_lessons(app)


def delete(app, lesson, words):
    if messagebox.askyesno("SaiA Teacher", words["confirm"]):
        app.db.delete_lesson(lesson["id"])
        show_lessons(app)


def show_form(app):
    app.load()
    language = app.settings["system_language"]
    words = LESSONS[language]
    app.header(words["add"])
    form = tk.Frame(app, bg=app.c["bg"])
    form.pack(fill="x", padx=48)

    def field(label, widget):
        app.label(form, label).pack(fill="x", pady=(6, 1))
        widget.pack(fill="x")
        return widget

    name = field(words["name"], app.entry(form))
    name.insert(0, app.settings["username"])
    subject = field(words["subject"], app.entry(form))
    teacher = field(words["teacher"], app.combo(form, [t["username"] for t in app.db.get_teachers()]))
    model = field(words["model"], app.combo(form, [m["model_name"] for m in app.db.get_models()]))
    curriculum = field(words["curriculum"], app.combo(form, app.db.get_curricula(language), state="normal"))
    teach_in = field(words["language"], app.combo(form, ["العربية", "Français", "English"]))
    teach_in.current(0)

    app.label(form, words["schedule"]).pack(fill="x", pady=(10, 2))
    row = tk.Frame(form, bg=app.c["bg"])
    row.pack(fill="x")
    chosen_days = [tk.BooleanVar(master=form) for _ in range(7)]
    for day, variable in zip(words["days"], chosen_days):
        ctk.CTkCheckBox(row, text=day, variable=variable, width=90,
                        text_color=app.c["fg"]).pack(side=app.side)
    start = field(words["start"], app.entry(form))
    duration = field(words["duration"], app.entry(form))
    duration.insert(0, "60")

    def save():
        days = [i for i, variable in enumerate(chosen_days) if variable.get()]
        clock = start.get().strip()
        required = [name, subject, teacher, model]
        if not all(w.get().strip() for w in required) or (days and not clock):
            return messagebox.showwarning("SaiA Teacher", words["fill"])
        try:
            if clock:
                clock = datetime.strptime(clock, "%H:%M").strftime("%H:%M")
            minutes = int(duration.get())
            if minutes <= 0:
                raise ValueError
        except ValueError:
            return messagebox.showwarning("SaiA Teacher", words["bad_time"])
        app.db.add_lesson((name.get().strip(), subject.get().strip(), teacher.get(), model.get(),
                           curriculum.get(), LANGUAGE_CODES[teach_in.current()], json.dumps(days),
                           clock, minutes, "[]"))
        show_lessons(app)

    app.button(form, words["save"], save, accent=True).pack(fill="x", pady=14)
