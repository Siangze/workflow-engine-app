import tkinter as tk
from tkinter import scrolledtext, ttk

from views.base_view import BaseView


class HelpView(tk.Toplevel):
    """Shows the manual, which can be edited in Settings."""

    def __init__(self, parent, manual_text, colors):
        super().__init__(parent)
        self.title("Manual")
        self.geometry("800x600")
        self.configure(bg=colors["bg"])

        frame = ttk.Frame(self, padding=20)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Manual", font=(BaseView.FONT, 18, "bold")).pack(anchor="w", pady=(0, 10))
        # Packed first so that it keeps its space when the window is small
        ttk.Button(frame, text="Close", command=self.destroy, style="big_Button.TButton").pack(
            side="bottom", pady=(20, 0)
        )
        text_area = scrolledtext.ScrolledText(
            frame, font=(BaseView.FONT, 14), bg=colors["bg"], fg=colors["text"],
            padx=10, pady=10, borderwidth=1, relief="solid", wrap="word"
        )
        text_area.pack(fill="both", expand=True)
        text_area.insert(tk.END, manual_text or "The manual is empty.")
        text_area.config(state="disabled")

        self.transient(parent)
        self.grab_set()
