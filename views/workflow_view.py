from tkinter import ttk

from .base_view import BaseView
from .components.canvas import WorkflowCanvas
from .components.log_area import LogArea
from .components.sidebar import Sidebar
from .event_bus import ViewEvents


class WorkflowView(BaseView):
    """Main window: sidebar on the left, flowchart and log on the right."""

    def __init__(self, root):
        self.root = root
        self.events = ViewEvents()
        self.setup_high_dpi()
        self.apply_styles(root)
        self._setup_layout()

    def _setup_layout(self):
        self.root.configure(bg=self.COLORS["bg"])
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        self.sidebar = Sidebar(self.root, self.events)
        self.sidebar.grid(row=0, column=0, sticky="nsew")

        right_panel = ttk.Frame(self.root, padding=(0, 0, 40, 40))
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.rowconfigure(0, weight=3)
        right_panel.rowconfigure(1, weight=1)
        right_panel.columnconfigure(0, weight=1)

        self.canvas = WorkflowCanvas(right_panel, self.events)
        self.canvas.grid(row=0, column=0, sticky="nsew", pady=(40, 20))
        self.log = LogArea(right_panel)
        self.log.grid(row=1, column=0, sticky="nsew")

        self.btn_stop = self._floating_button(right_panel, "⏹", 0, self.events.stop_clicked)
        self.btn_reset = self._floating_button(right_panel, "↺", -50, self.events.reset_clicked)
        self.btn_setting = self._floating_button(right_panel, "⚙️", -100, self.events.setting_clicked)
        self._floating_button(right_panel, "❓", -150, self.events.help_clicked)
        self.btn_stop.config(state="disabled")

    @staticmethod
    def _floating_button(parent, text, x, event):
        button = ttk.Button(parent, text=text, style="small_Button.TButton", command=event.emit)
        button.place(relx=0.98, rely=0.02, x=x, anchor="ne", width=40, height=40)
        return button

    @property
    def colors(self):
        return self.COLORS

    # --- Sidebar ---

    def set_flow_names(self, names):
        self.sidebar.set_flow_names(names)

    def select_flow(self, index):
        self.sidebar.select_flow(index)

    def set_flow_description(self, text):
        self.sidebar.set_description(text)

    def set_running(self, running):
        """Only Stop and Help are available while a workflow runs."""
        self.sidebar.set_running(running)
        self.btn_stop.config(state="normal" if running else "disabled")
        for button in (self.btn_reset, self.btn_setting):
            button.config(state="disabled" if running else "normal")

    # --- Flowchart ---

    def start_welcome_animation(self):
        self.canvas.start_welcome_animation(self.sidebar.icon_img)

    def stop_welcome_animation(self):
        self.canvas.stop_welcome_animation()

    def draw_workflow(self, steps, disabled_lines, selected_idx):
        self.canvas.draw_workflow(steps, disabled_lines, selected_idx)

    def update_node_colors(self, current_idx, error_idx, start_idx):
        self.canvas.update_node_colors(current_idx, error_idx, start_idx)

    def center_on_node(self, idx):
        self.canvas.center_on_node(idx)

    def animate_lines_step(self, idx, is_animating):
        self.canvas.animate_lines_step(idx, is_animating)
        if is_animating:
            self.root.after(50, self.events.animation_tick.emit)

    def show_tooltip(self, event, text):
        self.canvas.show_tooltip(event, text)

    def reset_view_state(self):
        self.canvas.reset_view()

    # --- Log ---

    def write_log(self, message, tag=None):
        self.log.write(message, tag)

    def clear_log(self):
        self.log.clear()
