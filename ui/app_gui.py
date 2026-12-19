import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import quote

from ui.i18n import HOME, LANGS, LESSONS, NAMES, TEXT
from ui.lessons import show_lessons

# Address that receives the mailto: messages (change it)
CONTACT_EMAIL = "2009.08.07hannachiabdo@gmail.com"

ROOT = Path(__file__).parent.parent

THEMES = {
    "dark": {"bg": "#000000", "fg": "#f5f5f7", "card": "#1c1c1e", "hover": "#2c2c2e",
             "accent": "#f5f5f7", "accent_hover": "#d2d2d7", "on_accent": "#000000", "select": "#48484a"},
    "light": {"bg": "#ffffff", "fg": "#1d1d1f", "card": "#f5f5f7", "hover": "#e8e8ed",
              "accent": "#1d1d1f", "accent_hover": "#424245", "on_accent": "#ffffff", "select": "#d2d2d7"},
}


class App(tk.Tk):
    def __init__(self, db, start_classroom, extensions):
        super().__init__()
        self.db = db  # created once by main.py
        self.start_classroom = start_classroom
        self.extensions = set(extensions)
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
        return self.art(f"{ {'google': 'gemini'}.get(name, name) }_logo.png", 22)

    def set_logo(self):
        self.images, self.logo_small = [], None
        try:
            if self.tk.call("tk", "windowingsystem") == "win32":
                import ctypes  # own taskbar icon instead of the Python one
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SaiA.Teacher")
            logo = tk.PhotoImage(file=str(ROOT / "ui/static/img/logo.png"))
            self.iconphoto(True, logo)
            self.logo_small = logo.subsample(max(1, logo.width() // 48))
        except (tk.TclError, OSError):
            pass  # the app still works without the logo

    def load(self):
        # Reload settings, apply language and theme, clear the window
        self.images = []  # pictures of the old widgets are no longer needed
        self.settings = self.db.get_settings()
        self.t = TEXT[self.settings["system_language"]]
        self.c = THEMES[self.settings["theme_mode"]]
        rtl = self.settings["system_language"] == "ar"
        self.side = "right" if rtl else "left"
        self.anchor = "e" if rtl else "w"
        for widget in self.winfo_children():
            widget.destroy()
        self.configure(bg=self.c["bg"])
        self.style_ttk()
        if self.logo_small:
            corner = tk.Label(self, image=self.logo_small, bg=self.c["bg"])
            corner.place(relx=0 if rtl else 1, rely=1, x=12 if rtl else -12, y=-12,
                         anchor="sw" if rtl else "se")

    def style_ttk(self):
        # Make the native ttk widgets (lists and scrollbar) follow the theme
        c = self.c
        style = ttk.Style(self)
        style.theme_use("clam")
        flat = {"bordercolor": c["card"], "lightcolor": c["card"], "darkcolor": c["card"]}
        style.configure("TCombobox", fieldbackground=c["card"], background=c["card"],
                        foreground=c["fg"], arrowcolor=c["fg"], insertcolor=c["fg"], padding=6, **flat)
        style.map("TCombobox", fieldbackground=[("readonly", c["card"])],
                  foreground=[("readonly", c["fg"])],
                  selectbackground=[("readonly", c["card"])],
                  selectforeground=[("readonly", c["fg"])])
        style.configure("Horizontal.TScrollbar", background=c["hover"], troughcolor=c["bg"],
                        arrowcolor=c["fg"], bordercolor=c["bg"], lightcolor=c["hover"], darkcolor=c["hover"])
        for option, value in (("background", c["card"]), ("foreground", c["fg"]),
                              ("selectBackground", c["accent"]), ("selectForeground", c["on_accent"])):
            self.option_add(f"*TCombobox*Listbox.{option}", value)

    def label(self, parent, text, size=11, bold=False, wrap=0):
        return tk.Label(
            parent, text=text, bg=parent["bg"], fg=self.c["fg"],
            font=("Segoe UI", size, "bold" if bold else "normal"),
            anchor=self.anchor, justify=self.side, wraplength=wrap
        )

    def button(self, parent, text, command, accent=False, icon=None):
        bg = self.c["accent" if accent else "card"]
        fg = self.c["on_accent" if accent else "fg"]
        hover = self.c["accent_hover" if accent else "hover"]
        widget = tk.Button(
            parent, text=text, command=command, relief="flat", bd=0, highlightthickness=0, cursor="hand2",
            bg=bg, fg=fg, activebackground=hover, activeforeground=fg,
            font=("Segoe UI", 11), padx=18, pady=9
        )
        if icon:
            widget.config(image=self.art(icon, 22), compound=self.side)
        widget.bind("<Enter>", lambda e: widget.config(bg=hover))
        widget.bind("<Leave>", lambda e: widget.config(bg=bg))
        return widget

    def entry(self, parent, secret=False):
        return tk.Entry(
            parent, show="*" if secret else "", relief="flat", highlightthickness=0, bd=6, bg=self.c["card"],
            fg=self.c["fg"], insertbackground=self.c["fg"], font=("Segoe UI", 11)
        )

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
        self.label(bar, "SaiA Teacher", 15, True).pack(side=self.side)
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

    # ---------- Session setup page ----------
    def header(self, title):
        top = tk.Frame(self, bg=self.c["bg"])
        top.pack(fill="x", padx=32, pady=(18, 12))
        self.button(top, self.t["back"], self.show_home).pack(side=self.side)
        self.label(top, title, 18, True).pack(side=self.side, padx=16)

    def choice(self, parent, **options):
        # A radio button drawn as a flat selectable row or card
        c = self.c
        return tk.Radiobutton(
            parent, indicatoron=0, tristatevalue="__none__", relief="flat", offrelief="flat",
            bd=0, highlightthickness=0, bg=c["card"], fg=c["fg"], selectcolor=c["select"], activebackground=c["hover"],
            activeforeground=c["fg"], disabledforeground=c["select"], font=("Segoe UI", 11), **options
        )

    def show_setup(self):
        self.load()
        t, c, s = self.t, self.c, self.settings
        self.files, self.photos = [], []
        self.header(t["setup"])

        # Packed first so the start button is never pushed off the window
        footer = tk.Frame(self, bg=c["bg"])
        footer.pack(side="bottom", fill="x", padx=32, pady=(8, 18))

        body = tk.Frame(self, bg=c["bg"])
        body.pack(fill="x", padx=20)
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
        teacher_lang = field(t["teacher_lang"], ttk.Combobox(data, values=NAMES, state="readonly", justify=self.side))
        teacher_lang.current(LANGS.index(s["teacher_language"]))
        subject = field(t["subject"], self.entry(data))
        subject.insert(0, s["subject"])
        curriculum = field(t["curriculum"], ttk.Combobox(data, values=self.db.get_curricula(s["system_language"]), justify=self.side))
        curriculum.set(s["curriculum"])
        email = field(t["report_email"], self.entry(data))
        email.insert(0, s["report_email"])
        for box in (name, subject):
            box.config(justify=self.side)
        if not s["gmail_connected"]:
            email.config(state="disabled", disabledbackground=c["card"])
            email.bind("<Button-1>", lambda e: messagebox.showwarning("SaiA Teacher", t["gmail_required"]))

        self.label(extra, t["prompt"]).pack(fill="x")
        prompt = tk.Text(extra, height=3, width=1, relief="flat", highlightthickness=0, bg=c["card"], fg=c["fg"], padx=10, pady=8,
                         insertbackground=c["fg"], font=("Segoe UI", 11), wrap="word")
        prompt.insert("1.0", s["initial_prompt"])
        prompt.tag_configure("side", justify=self.side)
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
        for kind in ("cloud", "local"):
            group = [m for m in models if m["model_type"] == kind]
            if group:
                self.label(extra, t[kind], 11, True).pack(fill="x", pady=(0, 4))
            for m in group:
                tag = t["billing"].get(m["billing"], m["billing"]) if kind == "cloud" else t["not_loaded"]
                self.choice(extra, text=f'{m["model_name"]}  ({tag})', variable=model, value=m["model_name"],
                            state="normal" if kind == "cloud" else "disabled", anchor=self.anchor,
                            image=self.logo(m["provider"]), compound=self.side,
                            padx=12, pady=2).pack(fill="x", pady=1)

        self.label(self, t["pick_teacher"], 13, True).pack(fill="x", padx=32, pady=(10, 6))
        strip = tk.Canvas(self, height=88, bg=c["bg"], highlightthickness=0)
        scroll = ttk.Scrollbar(self, orient="horizontal", command=strip.xview)
        inner = tk.Frame(strip, bg=c["bg"])
        window = strip.create_window(0, 0, window=inner, anchor="nw")
        strip.pack(fill="x", padx=32)

        def fit(event=None):
            width, need = strip.winfo_width(), inner.winfo_reqwidth()
            strip.itemconfigure(window, width=max(width, need))
            strip.configure(scrollregion=(0, 0, max(width, need), 88), xscrollcommand=scroll.set)
            if need > width:
                scroll.pack(fill="x", padx=32, after=strip)
            else:
                scroll.pack_forget()

        strip.bind("<Configure>", fit)

        teacher = tk.StringVar()
        for item in self.db.get_teachers():
            try:
                photo = tk.PhotoImage(file=str(ROOT / item["image_path"]))
                photo = photo.subsample(max(1, -(-photo.width() // 72)))
            except tk.TclError:
                photo = ""
            self.photos.append(photo)
            self.choice(
                inner, image=photo, compound=self.side, variable=teacher, value=item["username"],
                text=f'  {item["username"]}\n  {item["age"]} · {item["language"]}  ', padx=8, pady=8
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

            try:
                webbrowser.open(self.start_classroom(chosen["model_name"], teacher.get(), self.files))
            except Exception as e:
                messagebox.showerror("SaiA Teacher", str(e))

        self.button(footer, t["begin"], start, accent=True).pack(fill="x")

    # ---------- Settings page ----------
    def show_settings(self):
        self.load()
        t, c, s = self.t, self.c, self.settings

        self.header(t["settings"])

        body = tk.Frame(self, bg=c["bg"])
        body.pack(fill="both", expand=True, padx=20)
        left = tk.Frame(body, bg=c["bg"])
        left.pack(side=self.side, fill="both", expand=True, padx=10)
        right = tk.Frame(body, bg=c["bg"])
        right.pack(side=self.side, fill="both", expand=True, padx=10)

        # General settings
        row = tk.Frame(left, bg=c["bg"])
        row.pack(fill="x", pady=4)
        self.label(row, t["language"]).pack(side=self.side)
        lang = ttk.Combobox(row, values=NAMES, state="readonly", width=14)
        lang.current(LANGS.index(s["system_language"]))
        lang.bind("<<ComboboxSelected>>",
                  lambda e: self.change("system_language", LANGS[lang.current()]))
        lang.pack(side=self.side, padx=10)

        row = tk.Frame(left, bg=c["bg"])
        row.pack(fill="x", pady=4)
        self.label(row, t["theme"]).pack(side=self.side)
        theme = ttk.Combobox(row, values=[t["dark"], t["light"]], state="readonly", width=14)
        theme.current(0 if s["theme_mode"] == "dark" else 1)
        theme.bind("<<ComboboxSelected>>",
                   lambda e: self.change("theme_mode", ["dark", "light"][theme.current()]))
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
            self.button(
                row, t["save"],
                lambda p=provider, k=key: (
                    self.db.set_api_key(p, k.get().strip()),
                    messagebox.showinfo("SaiA Teacher", t["saved"])
                )
            ).pack(side=self.side)
            key.pack(side=self.side, fill="x", expand=True, padx=8, ipady=5)

        # Contact form (mailto:)
        self.label(right, t["contact"], 13, True).pack(fill="x", pady=(0, 6))
        kind = ttk.Combobox(right, values=t["kinds"], state="readonly")
        kind.current(0)
        kind.pack(fill="x", pady=4)
        message = tk.Text(right, height=6, relief="flat", bg=c["card"], fg=c["fg"],
                          insertbackground=c["fg"], font=("Segoe UI", 11))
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

    def permission_modal(self, flag, terms, fields):
        # fields: (label, is_secret) entries shown before the agreement checkbox
        t, c = self.t, self.c
        win = tk.Toplevel(self, bg=c["bg"], padx=20, pady=20)
        win.grab_set()

        self.label(win, terms, wrap=380).pack(fill="x", pady=(0, 12))

        entries = []
        for name, secret in fields:
            self.label(win, name).pack(fill="x")
            field = self.entry(win, secret)
            field.pack(fill="x", pady=(0, 8), ipady=5)
            entries.append(field)

        agree = tk.IntVar(value=self.settings[flag])
        tk.Checkbutton(
            win, text=t["agree"], variable=agree, bg=c["bg"], fg=c["fg"],
            selectcolor=c["card"], activebackground=c["bg"],
            activeforeground=c["fg"], anchor=self.anchor
        ).pack(fill="x", pady=8)

        def confirm():
            values = [e.get().strip() for e in entries]

            if agree.get() and not all(values):
                messagebox.showwarning("SaiA Teacher", t["fill"], parent=win)
                return

            if flag == "gmail_connected" and agree.get():
                self.db.set_gmail(*values)

            self.db.update_setting(flag, agree.get())
            win.destroy()
            self.show_settings()

        self.button(win, t["confirm"], confirm, accent=True).pack(fill="x")