import tkinter as tk
from tkinter import scrolledtext

from ..base_view import BaseView


class LogArea(BaseView):
    def __init__(self, parent):
        self.text_area = scrolledtext.ScrolledText(
            parent, height=10, font=(self.FONT, 12), bg=self.COLORS["bg"], fg=self.COLORS["text"],
            padx=15, pady=15, borderwidth=1, relief="flat", state="disabled"
        )
        self.text_area.tag_config("error", foreground="#A3293D")
        self.text_area.tag_config("success", foreground="#1F7A34")

    def grid(self, **kwargs):
        self.text_area.grid(**kwargs)

    def write(self, message, tag=None):
        self.text_area.config(state="normal")
        self.text_area.insert(tk.END, message, tag or ())
        self.text_area.see(tk.END)
        self.text_area.config(state="disabled")

    def clear(self):
        self.text_area.config(state="normal")
        self.text_area.delete("1.0", tk.END)
        self.text_area.config(state="disabled")
