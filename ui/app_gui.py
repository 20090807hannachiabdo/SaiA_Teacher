import base64
import html
import json
import threading
import tkinter as tk
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox
from urllib.parse import quote

import customtkinter as ctk

from storage.database import DatabaseManager
from ui.i18n import HOME, IELTS, LANGS, LESSONS, NAMES, TEXT, TIERS
from ui.lessons import show_lessons
from ui.widgets import Choice, Combo

# Address that receives the mailto: messages (change it)
CONTACT_EMAIL = "2009.08.07hannachiabdo@gmail.com"

ROOT = Path(__file__).parent.parent

from core.files import ALLOWED_EXTENSIONS

THEMES = {
    "dark": {"bg": "#000000", "fg": "#f5f5f7", "card": "#1c1c1e", "hover": "#2c2c2e",
             "accent": "#f5f5f7", "accent_hover": "#d2d2d7", "on_accent": "#000000", "select": "#48484a"},
    "light": {"bg": "#ffffff", "fg": "#1d1d1f", "card": "#f5f5f7", "hover": "#e8e8ed",
              "accent": "#1d1d1f", "accent_hover": "#424245", "on_accent": "#ffffff", "select": "#d2d2d7"},
}


KEY_PAGES = {
    "Google": "https://aistudio.google.com/apikey",
    "Groq": "https://console.groq.com/keys",
    "OpenRouter": "https://openrouter.ai/settings/keys",
    "OpenAI": "https://platform.openai.com/api-keys",
    "Anthropic": "https://console.anthropic.com/settings/keys",
    "DeepSeek": "https://platform.deepseek.com/api_keys",
}
# A free request per company that only succeeds with a valid key: (address, header, value prefix)
KEY_CHECKS = {
    "Google": ("https://generativelanguage.googleapis.com/v1beta/models", "x-goog-api-key", ""),
    "Groq": ("https://api.groq.com/openai/v1/models", "Authorization", "Bearer "),
    "OpenRouter": ("https://openrouter.ai/api/v1/key", "Authorization", "Bearer "),
    "OpenAI": ("https://api.openai.com/v1/models", "Authorization", "Bearer "),
    "Anthropic": ("https://api.anthropic.com/v1/models", "x-api-key", ""),
    "DeepSeek": ("https://api.deepseek.com/models", "Authorization", "Bearer "),
}


def check_key(provider, key):
    """Return "ok", "bad" or "unknown"."""
    if provider not in KEY_CHECKS:
        return "unknown"
    url, header, prefix = KEY_CHECKS[provider]
    request = urllib.request.Request(url, headers={
        header: prefix + key, "User-Agent": "SaiA-Teacher", "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(request, timeout=10):
            return "ok"
    except urllib.error.HTTPError as e:
        return "bad" if e.code in (400, 401, 403) else "unknown"
    except Exception:
        return "unknown"


ctk.deactivate_automatic_dpi_awareness()  # keeps the plain Tk layout sizes consistent


SKILLS = ("listening", "reading", "writing", "speaking")


def name_of(item):
    return item.get("name") or "Student"


class App(ctk.CTk):
    def __init__(self, database=None, start_classroom=None, allowed_extensions=None):
        super().__init__()
        self.db = database or DatabaseManager()
        self.start_classroom = start_classroom
        self.extensions = allowed_extensions or ALLOWED_EXTENSIONS
        self.title("SaiA Teacher")
        self.set_logo()
        self.geometry("1100x740")
        self.minsize(1000, 720)
        self.show_home()

    def art(self, name, max_width):
        """Illustration from ui/static/img, or None if the file is missing."""
        try:
            image = tk.PhotoImage(file=str(ROOT / "ui/static/img" / name))
            image = image.subsample(max(1, -(-image.width() // max_width)))
        except tk.TclError:
            return None
        self.images.append(image)  # Tk drops images that nobody references
        return image

    def logo(self, provider):
        name = provider.lower()
        name = {"google": "gemini"}.get(name, name)
        if self.settings["theme_mode"] == "dark" and (ROOT / "ui/static/img" / f"{name}_logo_dark.png").exists():
            return self.art(f"{name}_logo_dark.png", 22)
        return self.art(f"{name}_logo.png", 22)

    def set_logo(self):
        self.images, self.logo_small = [], None
        try:
            if self.tk.call("tk", "windowingsystem") == "win32":
                import ctypes  # own taskbar icon instead of the Python one
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SaiA.Teacher")
            logo = tk.PhotoImage(file=str(ROOT / "ui/static/img/logo.png"))
            self.iconphoto(True, logo)
            self._iconbitmap_method_called = True  # stops CustomTkinter from replacing our icon
            self.logo_small = logo.subsample(max(1, -(-logo.width() // 56)))
        except (tk.TclError, OSError):
            pass  # the app still works without the logo

    def load(self):
        # Reload settings, apply language and theme, clear the window
        self.settings = self.db.get_settings()
        self.t = TEXT[self.settings["system_language"]]
        self.c = THEMES[self.settings["theme_mode"]]
        rtl = self.settings["system_language"] == "ar"
        self.side = "right" if rtl else "left"
        self.anchor = "e" if rtl else "w"
        for widget in self.winfo_children():
            widget.destroy()
        ctk.set_appearance_mode(self.settings["theme_mode"])
        self.configure(fg_color=self.c["bg"])

    def label(self, parent, text, size=11, bold=False, wrap=0):
        return tk.Label(
            parent, text=text, bg=parent["bg"], fg=self.c["fg"],
            font=("Segoe UI", size, "bold" if bold else "normal"),
            anchor=self.anchor, justify=self.side, wraplength=wrap
        )

    def button(self, parent, text, command, accent=False, icon=None):
        return ctk.CTkButton(
            parent, text=text, command=command, corner_radius=10, height=38, width=0, cursor="hand2",
            fg_color=self.c["accent" if accent else "card"],
            hover_color=self.c["accent_hover" if accent else "hover"],
            text_color=self.c["on_accent" if accent else "fg"], font=("Segoe UI", 14, "bold" if accent else "normal"),
            image=self.art(icon, 22) if icon else None, compound=self.side,
        )

    def entry(self, parent, secret=False):
        return ctk.CTkEntry(
            parent, show="*" if secret else "", corner_radius=8, border_width=1, height=32,
            fg_color=self.c["card"], border_color=self.c["hover"], text_color=self.c["fg"], font=("Segoe UI", 14),
        )

    def combo(self, parent, values, **options):
        return Combo(parent, self.c, values, **options)

    def textbox(self, parent, height):
        return ctk.CTkTextbox(parent, height=height, corner_radius=8, wrap="word",
                              fg_color=self.c["card"], text_color=self.c["fg"], font=("Segoe UI", 14))

    def change(self, key, value):
        self.db.update_setting(key, value)
        self.show_settings()

    # ---------- Home page ----------
    def show_home(self):
        self.load()
        c, h = self.c, HOME[self.settings["system_language"]]
        other = "left" if self.side == "right" else "right"

        bar = tk.Frame(self, bg=c["bg"])
        bar.pack(fill="x", padx=48, pady=(24, 0))
        self.show_logo(bar, self.side)
        self.label(bar, "SaiA Teacher", 15, True).pack(side=self.side, padx=10)
        self.button(bar, self.t["settings"], self.show_settings).pack(side=other)
        self.label(self, h["note"], 10).pack(side="bottom", fill="x", padx=48, pady=20)

        body = tk.Frame(self, bg=c["bg"])
        body.pack(fill="both", expand=True, padx=48)
        for column in (0, 1):
            body.columnconfigure(column, weight=1, uniform="half")
        body.rowconfigure(0, weight=1)
        first = 1 if self.side == "right" else 0

        hero = tk.Frame(body, bg=c["bg"])
        hero.grid(row=0, column=first, sticky="ew")
        self.label(hero, h["title"], 32, True).pack(fill="x")
        self.label(hero, h["intro"], 13, wrap=420).pack(fill="x", pady=(16, 28))
        buttons = tk.Frame(hero, bg=c["bg"])
        buttons.pack(fill="x")
        self.button(buttons, self.t["start"], self.start_lesson, accent=True).pack(side=self.side)
        self.button(buttons, LESSONS[self.settings["system_language"]]["title"],
                    lambda: show_lessons(self)).pack(side=self.side, padx=8)
        picture = self.art("hero.png", 400)
        if picture:
            tk.Label(hero, image=picture, bg=c["bg"]).pack(side="bottom", pady=(24, 0), anchor=self.anchor)

        info = tk.Frame(body, bg=c["bg"])
        info.grid(row=0, column=1 - first, sticky="ew", padx=24)
        self.label(info, h["head"], 13, True).pack(fill="x", pady=(0, 10))
        for title, text in h["rows"]:
            tk.Frame(info, bg=c["hover"], height=1).pack(fill="x")
            self.label(info, title, 13, True).pack(fill="x", pady=(14, 2))
            self.label(info, text, 11, wrap=400).pack(fill="x", pady=(0, 14))

    def start_lesson(self):
        # Cloud models need the API key of their provider
        keys = [self.db.get_api_key(m["provider"])
                for m in self.db.get_models() if m["model_type"] == "cloud"]

        if not any(keys):
            messagebox.showwarning("SaiA Teacher", self.t["no_key"])
            self.show_settings()
            return

        self.show_setup()

    def show_logo(self, parent, side):
        if self.logo_small:
            tk.Label(parent, image=self.logo_small, bg=self.c["bg"]).pack(side=side)

    # ---------- Session setup page ----------
    def header(self, title):
        top = tk.Frame(self, bg=self.c["bg"])
        top.pack(fill="x", padx=32, pady=(18, 12))
        self.button(top, self.t["back"], self.show_home).pack(side=self.side)
        self.label(top, title, 18, True).pack(side=self.side, padx=16)
        self.show_logo(top, "left" if self.side == "right" else "right")

    def show_setup(self):
        self.load()
        t, c, s = self.t, self.c, self.settings
        self.files, self.photos = [], []
        self.header(t["setup"])

        # Packed first so the start button is never pushed off the window
        footer = tk.Frame(self, bg=c["bg"])
        footer.pack(side="bottom", fill="x", padx=32, pady=(8, 18))

        page = ctk.CTkScrollableFrame(self, fg_color=c["bg"])  # packed after the teachers
        body = tk.Frame(page, bg=c["bg"])
        body.pack(fill="x")
        for column in (0, 1):
            body.columnconfigure(column, weight=1, uniform="half")
        first = 1 if self.side == "right" else 0
        data = tk.Frame(body, bg=c["bg"])
        data.grid(row=0, column=first, sticky="new", padx=12)
        extra = tk.Frame(body, bg=c["bg"])
        extra.grid(row=0, column=1 - first, sticky="new", padx=12)

        def field(title, widget):
            self.label(data, title).pack(fill="x")
            widget.pack(fill="x", pady=(2, 8))
            return widget

        name = field(t["name"], self.entry(data))
        name.insert(0, s["username"])
        teacher_lang = field(t["teacher_lang"], self.combo(data, NAMES, justify=self.side))
        teacher_lang.current(LANGS.index(s["teacher_language"]))
        subject = field(t["subject"], self.entry(data))
        subject.insert(0, s["subject"])
        curriculum = field(t["curriculum"], self.combo(data, self.db.get_curricula(s["system_language"]), state="normal", justify=self.side))
        curriculum.set(s["curriculum"])
        email = field(t["report_email"], self.entry(data))
        email.insert(0, s["report_email"])
        for box in (name, subject):
            box.configure(justify=self.side)
        if not s["gmail_connected"]:
            email.configure(state="disabled")
            email.bind("<Button-1>", lambda e: messagebox.showwarning("SaiA Teacher", t["gmail_required"]))

        self.label(extra, t["prompt"]).pack(fill="x")
        prompt = self.textbox(extra, 76)
        prompt.insert("1.0", s["initial_prompt"])
        prompt.tag_config("side", justify=self.side)
        prompt.tag_add("side", "1.0", "end")
        prompt.pack(fill="x", pady=(2, 8))

        files_label = self.label(extra, "", wrap=440)

        def attach():
            paths = filedialog.askopenfilenames(
                filetypes=[("Documents", " ".join(f"*{e}" for e in sorted(self.extensions)))]
            )
            for path in paths:
                if Path(path).suffix.lower() in self.extensions:
                    self.files.append(path)
                else:
                    messagebox.showwarning("SaiA Teacher", t["bad_file"].format(name=Path(path).name))
            files_label.config(text=", ".join(Path(p).name for p in self.files))

        self.button(extra, t["attach"], attach).pack(fill="x")
        files_label.pack(fill="x")

        model = tk.StringVar(value=s["selected_model"])
        models = self.db.get_models()
        tiers = TIERS[s["system_language"]]
        other = "left" if self.side == "right" else "right"
        closed = "◂" if self.side == "right" else "▸"
        tier_colors = {"premium": "#8b5cf6", "balanced": "#3b82f6", "fast": "#10b981", "economy": "#f59e0b"}

        cloud = [m for m in models if m["model_type"] == "cloud"]
        enabled = {p: bool(self.db.get_api_key(p)) for p in dict.fromkeys(m["provider"] for m in cloud)}
        # If the chosen model belongs to a company without a key, pick a usable one instead
        owner = {m["model_name"]: m["provider"] for m in cloud}
        if not enabled.get(owner.get(model.get())):
            usable = [m for m in cloud if enabled[m["provider"]]]
            if usable:
                model.set(next((m for m in usable if m.get("tier") == "balanced"), usable[0])["model_name"])

        def tag(parent, text, bg, fg="#ffffff", width=0):
            return tk.Label(parent, text=text, bg=bg, fg=fg, font=("Segoe UI", 9, "bold"), width=width, padx=6, pady=2)

        def model_row(parent, m, tags, available=True):
            # Radio button on the start side, small colored tags (not in parentheses) on the other side
            row = tk.Frame(parent, bg=c["bg"])
            row.pack(fill="x", pady=1)
            for text, bg, fg, width in tags:
                tag(row, text, bg, fg, width).pack(side=other, padx=2)
            Choice(row, c, model, m["model_name"], text=m["model_name"],
                        state="normal" if available else "disabled", anchor=self.anchor,
                        height=28).pack(side=self.side, fill="x", expand=True)

        panels = []  # (show function, items frame): only one company is open at a time

        def company(provider, group):
            on = enabled[provider]
            head = tk.Frame(extra, bg=c["card"], cursor="hand2")
            head.pack(fill="x", pady=(4, 1), ipady=6)
            arrow = tk.Label(head, text=closed, bg=c["card"], fg=c["fg"])
            arrow.pack(side=self.side, padx=8)
            icon = self.logo(provider)
            if icon:
                tk.Label(head, image=icon, bg=c["card"]).pack(side=self.side, padx=(0, 8))
            tk.Label(head, text=provider, bg=c["card"], fg=c["fg"], font=("Segoe UI", 11, "bold")).pack(side=self.side)
            picked = tk.StringVar()  # the chosen model shown on the closed row
            tk.Label(head, textvariable=picked, bg=c["card"], fg="#86868b", font=("Segoe UI", 9)).pack(side=self.side, padx=10)
            tk.Label(head, text="●  " + (t["on"] if on else t["off"]), bg=c["card"],
                     fg="#16a34a" if on else "#dc2626", font=("Segoe UI", 10, "bold")).pack(side=other, padx=10)

            items = tk.Frame(extra, bg=c["bg"])
            for m in group:
                tier = m.get("tier")
                tags = [(tiers.get(tier, tier), tier_colors.get(tier, c["hover"]), "#ffffff", 10)] if tier else []
                free = m["billing"] == "free"
                tags.append((t["billing"].get(m["billing"], m["billing"]),
                             "#16a34a" if free else c["hover"], "#ffffff" if free else c["fg"], 8))
                model_row(items, m, tags, available=on)
            if not on:  # explain why the models are greyed out and how to fix it
                hint = tk.Frame(items, bg=c["bg"])
                hint.pack(fill="x", pady=(2, 6))
                self.button(hint, t["settings"], self.show_settings).pack(side=self.side)
                self.label(hint, t["no_provider_key"].format(provider=provider), 10, wrap=300).pack(
                    side=self.side, padx=10)

            def show(opened):
                if opened:
                    items.pack(fill="x", after=head)
                else:
                    items.pack_forget()
                arrow.config(text="▾" if opened else closed)

            def toggle(event=None):
                opened = not items.winfo_manager()
                for sibling_show, _ in panels:
                    sibling_show(False)
                show(opened)

            names = {m["model_name"] for m in group}

            def refresh(*args):
                picked.set("·  " + model.get() if model.get() in names else "")

            panels.append((show, items))
            model.trace_add("write", refresh)
            refresh()
            for widget in (head, *head.winfo_children()):
                widget.bind("<Button-1>", toggle)
            if model.get() in names:
                show(True)

        if cloud:
            self.label(extra, t["cloud"], 11, True).pack(fill="x", pady=(0, 4))
        for provider in sorted(enabled, key=lambda p: not enabled[p]):  # companies with a key first
            company(provider, [m for m in cloud if m["provider"] == provider])

        local = [m for m in models if m["model_type"] == "local"]
        if local:
            self.label(extra, t["local"], 11, True).pack(fill="x", pady=(8, 4))
        for m in local:
            model_row(extra, m, [(t["not_loaded"], c["hover"], c["fg"], 0)], available=False)

        title = self.label(self, t["pick_teacher"], 13, True)
        strip = tk.Canvas(self, height=88, bg=c["bg"], highlightthickness=0)
        scroll = ctk.CTkScrollbar(self, orientation="horizontal", command=strip.xview)
        inner = tk.Frame(strip, bg=c["bg"])
        window = strip.create_window(0, 0, window=inner, anchor="nw")
        strip.pack(side="bottom", fill="x", padx=32)
        title.pack(side="bottom", fill="x", padx=32, pady=(8, 4))
        page.pack(fill="both", expand=True, padx=14)

        def fit(event=None):
            width, need = strip.winfo_width(), inner.winfo_reqwidth()
            strip.itemconfigure(window, width=max(width, need))
            height = inner.winfo_reqheight()
            strip.configure(height=height, scrollregion=(0, 0, max(width, need), height), xscrollcommand=scroll.set)
            if need > width:
                scroll.pack(side="bottom", fill="x", padx=32, before=strip)
            else:
                scroll.pack_forget()

        strip.bind("<Configure>", fit)
        inner.bind("<Configure>", fit)

        teacher = tk.StringVar()
        for item in self.db.get_teachers():
            try:
                photo = tk.PhotoImage(file=str(ROOT / item["image_path"]))
                photo = photo.subsample(max(1, -(-max(photo.width(), photo.height()) // 72)))
            except tk.TclError:
                photo = None
            self.photos.append(photo)
            Choice(
                inner, c, teacher, item["username"], image=photo, compound=self.side,
                text=f'  {item["username"]}\n  {item["age"]} · {item["language"]}  ', height=86
            ).pack(side=self.side, padx=(0, 10) if self.side == "left" else (10, 0))

        def start():
            chosen = next((m for m in models if m["model_name"] == model.get()), None)

            if not name.get().strip() or not subject.get().strip() or not chosen or not teacher.get():
                messagebox.showwarning("SaiA Teacher", t["required"])
                return

            if chosen["model_type"] == "cloud" and not self.db.get_api_key(chosen["provider"]):
                messagebox.showwarning("SaiA Teacher", t["no_provider_key"].format(provider=chosen["provider"]))
                return

            values = {
                "username": name.get().strip(),
                "teacher_language": LANGS[teacher_lang.current()],
                "subject": subject.get().strip(),
                "curriculum": curriculum.get().strip(),
                "initial_prompt": prompt.get("1.0", "end").strip(),
                "report_email": email.get().strip(),
                "selected_model": chosen["model_name"],
            }
            for key, value in values.items():
                self.db.update_setting(key, value)

            self.busy(begin)
            # Teacher and files are kept for the classroom (next step)
            self.session = {"teacher": teacher.get(), "files": self.files}
            try:
                start = self.start_classroom
                if start is None:
                    from core.server import start_classroom as start
                webbrowser.open(start(chosen["model_name"], teacher.get(), self.files))
            except Exception as e:
                messagebox.showerror("SaiA Teacher", str(e))

        begin = self.button(footer, t["begin"], start, accent=True)
        begin.pack(fill="x")

    # ---------- Settings page ----------
    def show_settings(self):
        self.load()
        t, c, s = self.t, self.c, self.settings

        self.header(t["settings"])

        body = ctk.CTkScrollableFrame(self, fg_color=c["bg"])
        body.pack(fill="both", expand=True, padx=20)
        left = tk.Frame(body, bg=c["bg"])
        left.pack(side=self.side, fill="both", expand=True, padx=10)
        right = tk.Frame(body, bg=c["bg"])
        right.pack(side=self.side, fill="both", expand=True, padx=10)

        # General settings
        row = tk.Frame(left, bg=c["bg"])
        row.pack(fill="x", pady=4)
        self.label(row, t["language"]).pack(side=self.side)
        lang = self.combo(row, NAMES, width=150)
        lang.current(LANGS.index(s["system_language"]))
        lang.configure(command=
                  lambda _: self.change("system_language", LANGS[lang.current()]))
        lang.pack(side=self.side, padx=10)

        row = tk.Frame(left, bg=c["bg"])
        row.pack(fill="x", pady=4)
        self.label(row, t["theme"]).pack(side=self.side)
        theme = self.combo(row, [t["dark"], t["light"]], width=150)
        theme.current(0 if s["theme_mode"] == "dark" else 1)
        theme.configure(command=
                   lambda _: self.change("theme_mode", ["dark", "light"][theme.current()]))
        theme.pack(side=self.side, padx=10)

        # One API key per provider
        self.label(left, t["keys"], 13, True).pack(fill="x", pady=(20, 6))
        providers = dict.fromkeys(
            m["provider"] for m in self.db.get_models() if m["model_type"] == "cloud"
        )
        for provider in providers:
            row = tk.Frame(left, bg=c["bg"])
            row.pack(fill="x", pady=4)
            name = self.label(row, provider)
            icon = self.logo(provider)
            name.config(width=120 if icon else 10, image=icon or "", compound=self.side)
            name.pack(side=self.side)
            key = self.entry(row, secret=True)
            key.insert(0, self.db.get_api_key(provider) or "")
            status = self.label(left, "", 9)
            self.button(row, t["save"], lambda p=provider, k=key, st=status: self.save_key(p, k.get(), st)
                        ).pack(side=self.side)
            if provider in KEY_PAGES:
                self.button(row, IELTS[s["system_language"]]["get_key"],
                            lambda p=provider: webbrowser.open(KEY_PAGES[p])).pack(side=self.side, padx=4)
            key.pack(side=self.side, fill="x", expand=True, padx=8, ipady=5)
            status.pack(fill="x")

        self.ielts_card(right)

        # Contact form (mailto:)
        self.label(right, t["contact"], 13, True).pack(fill="x", pady=(0, 6))
        kind = self.combo(right, t["kinds"])
        kind.current(0)
        kind.pack(fill="x", pady=4)
        message = self.textbox(right, 110)
        message.pack(fill="x", pady=4)
        self.button(
            right, t["send"],
            lambda: webbrowser.open(
                f"mailto:{CONTACT_EMAIL}?subject={quote(kind.get())}"
                f"&body={quote(message.get('1.0', 'end').strip())}"
            )
        ).pack(fill="x", pady=4)

        # Permission cards
        self.label(right, t["features"], 13, True).pack(fill="x", pady=(20, 6))
        self.button(
            right, f'{t["gmail"]}  —  {t["on"] if s["gmail_connected"] else t["off"]}',
            lambda: self.permission_modal(
                "gmail_connected", t["terms_gmail"],
                [(t["sender"], False), (t["password"], True)]
            ), icon="gmail_logo.png"
        ).pack(fill="x", pady=4)
        self.button(
            right, f'{t["url"]}  —  {t["on"] if s["url_permission_granted"] else t["off"]}',
            lambda: self.permission_modal("url_permission_granted", t["terms_url"], []), icon="url_logo.png"
        ).pack(fill="x", pady=4)

    # ---------- Direct IELTS test ----------
    def ielts_card(self, parent):
        words = IELTS[self.settings["system_language"]]
        card = ctk.CTkFrame(parent, fg_color=self.c["card"], corner_radius=14)
        card.pack(fill="x", pady=(0, 18))
        inner = tk.Frame(card, bg=self.c["card"])
        inner.pack(fill="x", padx=16, pady=14)
        self.label(inner, words["title"], 14, True).pack(fill="x")
        self.label(inner, words["note"], 10, wrap=420).pack(fill="x", pady=(2, 8))
        names = [m["model_name"] for m in self.db.get_models()
                 if m["model_type"] == "cloud" and self.db.get_api_key(m["provider"])]
        model = self.combo(inner, names)
        chosen = self.settings["selected_model"]
        model.set(chosen if chosen in names else next(iter(names), ""))
        model.pack(fill="x", pady=(0, 8))
        go = self.button(inner, words["start"], lambda: self.start_ielts(model.get(), go), accent=True)
        go.pack(fill="x")
        self.button(inner, words["results"], self.show_results).pack(fill="x", pady=(6, 0))

    def start_ielts(self, model_name, button):
        words = IELTS[self.settings["system_language"]]
        if not model_name:
            messagebox.showwarning("SaiA Teacher", self.t["no_key"])
            return
        name = self.settings["username"].strip()
        if not name:  # printed on the certificate
            name = (ctk.CTkInputDialog(title="SaiA Teacher", text=words["name"]).get_input() or "").strip()
            if not name:
                return
        self.busy(button)
        curriculum = next((n for n in self.db.get_curricula("en") if "ielts" in n.lower()), "IELTS")
        values = {"username": name, "teacher_language": "en", "subject": "English",
                  "curriculum": curriculum, "initial_prompt": "", "selected_model": model_name}
        for key, value in values.items():
            self.db.update_setting(key, value)
        try:
            start = self.start_classroom
            if start is None:
                from core.server import start_classroom as start
            webbrowser.open(start(model_name, "James", []) + "&autostart=1")
        except Exception as e:
            messagebox.showerror("SaiA Teacher", str(e))

    def busy(self, button):
        # Shows that the room is opening and blocks a second click
        text = button.cget("text")
        button.configure(state="disabled", text=IELTS[self.settings["system_language"]]["opening"])
        self.update_idletasks()
        self.after(5000, lambda: button.winfo_exists() and button.configure(state="normal", text=text))

    def save_key(self, provider, key, status):
        words, key, result = IELTS[self.settings["system_language"]], key.strip(), []
        self.db.set_api_key(provider, key)
        if not key:
            status.config(text=self.t["saved"])
            return
        status.config(text=words["checking"], fg="#86868b")
        threading.Thread(target=lambda: result.append(check_key(provider, key)), daemon=True).start()

        def poll():  # Tk may only be updated from this thread
            if not status.winfo_exists():
                return
            if not result:
                self.after(200, poll)
                return
            color = {"ok": "#16a34a", "bad": "#dc2626", "unknown": "#d97706"}[result[0]]
            status.config(text=words[result[0]], fg=color)

        poll()

    # ---------- My IELTS results ----------
    def show_results(self):
        self.load()
        words = IELTS[self.settings["system_language"]]
        self.header(words["results"])
        page = ctk.CTkScrollableFrame(self, fg_color=self.c["bg"])
        page.pack(fill="both", expand=True, padx=32, pady=(0, 20))
        try:
            results = json.loads((self.db.data_path / "ielts_results.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            results = []
        if not results:
            self.label(page, words["empty"], 13).pack(fill="x", pady=30)
        previous, cards = {}, []
        for item in results:  # oldest first, to show the change since the last attempt
            name, overall = item.get("name"), item.get("overall")
            change = f"  ({overall - previous[name]:+.1f})" if name in previous else ""
            previous[name] = overall
            cards.append((item, change))
        for item, change in reversed(cards):
            card = tk.Frame(page, bg=self.c["card"], padx=18, pady=12)
            card.pack(fill="x", pady=5)
            self.label(card, f'{item["date"]}   {name_of(item)}', 10).pack(fill="x")
            self.label(card, f'Overall {item.get("overall")}{change}', 16, True).pack(fill="x")
            parts = [f"{k.title()} {item[k]}" for k in SKILLS if k in item]
            self.label(card, "   ".join(parts), 10).pack(fill="x")
            if len(parts) == len(SKILLS):
                self.button(card, words["certificate"], lambda i=item: self.print_certificate(i)
                            ).pack(side=self.side, pady=(6, 0))

    def print_certificate(self, item):
        try:
            logo = base64.b64encode((ROOT / "ui/static/img/logo.png").read_bytes()).decode()
        except OSError:
            logo = ""
        scores = "".join(f"<td>{k.title()}<br><b>{item[k]}</b></td>" for k in (*SKILLS, "overall"))
        page = f"""<!DOCTYPE html><meta charset="utf-8"><title>SaiA certificate</title><style>
@page {{ size: A4 landscape; margin: 8mm }}
body {{ font-family: Georgia, serif; text-align: center; color: #12306b; margin: 0 }}
main {{ border: 10px double #12306b; padding: 30px }} img {{ height: 90px }} h1 {{ font-size: 40px }}
h2 {{ color: #111; border-bottom: 2px solid #b08d3e; display: inline-block; padding: 0 60px }}
table {{ margin: 25px auto; border-spacing: 12px }} td {{ border: 1px solid #12306b; padding: 12px 20px }}
b {{ font-size: 30px }} @media print {{ button {{ display: none }} }}</style>
<main><img src="data:image/png;base64,{logo}" alt=""><h1>IELTS Practice Certificate</h1>
<p>This certifies that</p><h2>{html.escape(name_of(item))}</h2>
<p>completed all four skills of the practice test</p><table><tr>{scores}</tr></table>
<p>Date: {html.escape(item["date"])}</p>
<small>Practice estimate by SaiA Teacher. Not an official IELTS result.</small></main>
<p><button onclick="print()">Print / PDF</button></p>"""
        path = self.db.data_path / "certificate.html"
        path.write_text(page, encoding="utf-8")
        webbrowser.open(path.as_uri())

    def permission_modal(self, flag, terms, fields):
        # fields: (label, is_secret) entries shown before the agreement checkbox
        t, c = self.t, self.c
        window = ctk.CTkToplevel(self, fg_color=c["bg"])
        window._iconbitmap_method_called = True
        window.after(100, window.grab_set)
        win = tk.Frame(window, bg=c["bg"], padx=20, pady=20)
        win.pack(fill="both", expand=True)

        self.label(win, terms, wrap=380).pack(fill="x", pady=(0, 12))

        entries = []
        for name, secret in fields:
            self.label(win, name).pack(fill="x")
            field = self.entry(win, secret)
            field.pack(fill="x", pady=(0, 8), ipady=5)
            entries.append(field)

        agree = tk.IntVar(value=self.settings[flag])
        ctk.CTkCheckBox(win, text=t["agree"], variable=agree, text_color=c["fg"]).pack(anchor=self.anchor, pady=8)

        def confirm():
            values = [e.get().strip() for e in entries]

            if agree.get() and not all(values):
                messagebox.showwarning("SaiA Teacher", t["fill"], parent=window)
                return

            if flag == "gmail_connected" and agree.get():
                self.db.set_gmail(*values)

            self.db.update_setting(flag, agree.get())
            window.destroy()
            self.show_settings()

        self.button(win, t["confirm"], confirm, accent=True).pack(fill="x")
