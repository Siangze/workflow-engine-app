import tkinter as tk
from tkinter import ttk

class BaseView:
    """Base class for managing styles and high-DPI settings."""
    
    FONT = "Segoe UI"
    COLORS = {
        "bg": "#FFFFFF", "sidebar": "#F5F5F5", "accent": "#002F6C", "text": "#333333",
        "node_start": "#002F6C", "node_pending": "#00DEB6", "node_finished": "#FFFFFF", 
        "node_running": "#002F6C", "node_skipped": "#E0E0E0", "node_error": "#F78C9C", "line": "#333333"
    }

    @staticmethod
    def setup_high_dpi():
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except (ImportError, AttributeError, OSError):
            pass  # not Windows, or a version without this setting

    @classmethod
    def apply_styles(cls, root):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TFrame', background=cls.COLORS["bg"])
        style.configure('Sidebar.TFrame', background=cls.COLORS["sidebar"])
        style.configure('TLabel', background=cls.COLORS["bg"], foreground=cls.COLORS["text"], font=(cls.FONT, 18))
        
        # Combobox
        style.configure('TCombobox', font=(cls.FONT, 18, 'bold'), padding=10, fieldbackground=cls.COLORS['bg'], background=cls.COLORS['bg'])
        style.map('TCombobox', fieldbackground=[('readonly', cls.COLORS['bg'])], selectBackground=[('readonly', cls.COLORS['bg'])], selectForeground=[('readonly', '#FFFFFF')])
        root.option_add('*TCombobox*Listbox.background', cls.COLORS['bg'])
        root.option_add('*TCombobox*Listbox.foreground', cls.COLORS['text'])
        root.option_add('*TCombobox*Listbox.font', (cls.FONT, 16))
        
        # Buttons
        style.configure('big_Button.TButton', font=(cls.FONT, 18, 'bold'), foreground=cls.COLORS['bg'], background=cls.COLORS["accent"], padding=10, relief='flat', borderwidth=0)
        style.map('big_Button.TButton', foreground=[('disabled', '#FFFFFF'), ('active', cls.COLORS['text'])], background=[('disabled', '#9AA7B8'), ('active', '#00DEB6')])
        
        style.configure('small_Button.TButton', font=(cls.FONT, 12, 'bold'), foreground=cls.COLORS['bg'], background=cls.COLORS["accent"], padding=5, relief='flat', borderwidth=0)
        style.map('small_Button.TButton', foreground=[('disabled', '#FFFFFF'), ('active', cls.COLORS['text'])], background=[('disabled', '#9AA7B8'), ('active', '#00DEB6')])

        # Scrollbar
        style.layout('NoArrow.Vertical.TScrollbar', 
                     [('Vertical.Scrollbar.trough',
                       {'children': [('Vertical.Scrollbar.thumb', 
                                      {'expand': '1', 'sticky': 'nswe'})],
                        'sticky': 'nswe'})])
