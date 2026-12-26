import tkinter as tk
from tkinter import ttk

from resource_helper import get_resource_path

from ..base_view import BaseView


class Sidebar(BaseView):
    """Workflow dropdown, its description and the Start button."""

    def __init__(self, parent, events):
        self.events = events
        self.frame = ttk.Frame(parent, style="Sidebar.TFrame", padding=30)

        self.icon_img = tk.PhotoImage(master=parent, file=get_resource_path("configs/icon.png"))
        ttk.Label(
            self.frame, text="  Workflow Engine", image=self.icon_img, compound="left",
            font=(self.FONT, 20, "bold"), background=self.COLORS["sidebar"]
        ).pack(anchor="w", pady=(0, 10))

        self.combo = ttk.Combobox(self.frame, state="readonly", font=(self.FONT, 18, "bold"), justify="center")
        self.combo.pack(fill="x", pady=(5, 25))
        self.combo.bind("<<ComboboxSelected>>", self._on_combo_selected)

        self.msg_desc = tk.Message(
            self.frame, text="Please select a workflow...", width=280, bg=self.COLORS["sidebar"],
            fg=self.COLORS["text"], font=(self.FONT, 16)
        )
        self.msg_desc.pack(fill="x", pady=10)

        self.btn_run = ttk.Button(
            self.frame, text="▶ Start", style="big_Button.TButton", command=self.events.run_clicked.emit
        )
        self.btn_run.pack(side="bottom", fill="x")

    def grid(self, **kwargs):
        self.frame.grid(**kwargs)

    def set_flow_names(self, names):
        self.combo["values"] = names

    def select_flow(self, index):
        if index < 0:
            self.combo.set("")
        else:
            self.combo.current(index)

    def set_description(self, text):
        self.msg_desc.config(text=text)

    def set_running(self, running):
        self.combo.config(state="disabled" if running else "readonly")
        self.btn_run.config(state="disabled" if running else "normal")

    def _on_combo_selected(self, event):
        self.combo.selection_clear()
        self.events.flow_changed.emit(self.combo.current())
