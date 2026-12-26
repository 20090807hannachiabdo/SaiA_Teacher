"""Small CustomTkinter widgets shared by the pages."""
import customtkinter as ctk


class Combo(ctk.CTkComboBox):
    """Themed drop-down list with the current() method of ttk.Combobox."""

    def __init__(self, master, colors, values, state="readonly", **options):
        super().__init__(
            master, values=list(values), state=state, corner_radius=8, border_width=1, height=32,
            fg_color=colors["card"], border_color=colors["hover"], button_color=colors["hover"],
            button_hover_color=colors["select"], text_color=colors["fg"],
            dropdown_fg_color=colors["card"], dropdown_text_color=colors["fg"],
            dropdown_hover_color=colors["hover"], font=("Segoe UI", 14), **options)
        self.set("")

    def current(self, index=None):
        values = self.cget("values")
        if index is None:
            return values.index(self.get()) if self.get() in values else -1
        self.set(values[index])


class Choice(ctk.CTkButton):
    """A button that behaves like a radio button."""

    def __init__(self, master, colors, variable, value, **options):
        super().__init__(
            master, command=lambda: variable.set(value), corner_radius=10, width=0,
            hover_color=colors["hover"], text_color=colors["fg"],
            text_color_disabled="#86868b", font=("Segoe UI", 14), **options)

        def paint(*_):
            if self.winfo_exists():
                self.configure(fg_color=colors["select" if variable.get() == value else "card"])

        variable.trace_add("write", paint)
        paint()