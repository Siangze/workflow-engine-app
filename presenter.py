import os
import queue
import threading
import time
from tkinter import messagebox

import runner
from setting import flow_labels
from view_help import HelpView
from view_setting import SettingsView

POLL_MS = 40


class WorkflowPresenter:
    """Connects the view to the model and runs workflows on a worker thread."""

    def __init__(self, root):
        self.root = root
        self.model = None
        self.view = None
        self.runner = None
        self.flow_keys = []
        self.current_step_index = -1
        self.active_line_idx = -1
        # Tkinter is not thread-safe, so the worker only puts events here
        # and the main thread applies them to the screen.
        self.events = queue.Queue()

    def init_app(self, model, view):
        self.model = model
        self.view = view
        self._refresh_flow_list()
        self.view.start_welcome_animation()
        self._bind_events()
        self.root.protocol("WM_DELETE_WINDOW", self.handle_close)

    def _bind_events(self):
        events = self.view.events
        events.flow_changed.connect(self.handle_flow_change)
        events.node_clicked.connect(self.handle_node_click)
        events.node_hover.connect(self.handle_hover)
        events.run_clicked.connect(self.handle_run_click)
        events.stop_clicked.connect(self.handle_stop_click)
        events.reset_clicked.connect(self.handle_reset_click)
        events.setting_clicked.connect(self.handle_setting_click)
        events.help_clicked.connect(self.handle_help_click)
        events.line_canceled.connect(self.handle_line_cancel)
        events.animation_tick.connect(self.trigger_animation)

    # --- Choosing and preparing a workflow ---

    def _refresh_flow_list(self):
        labels = flow_labels(self.model.config)
        self.flow_keys = [key for _, key in labels]
        self.view.set_flow_names([label for label, _ in labels])

    def _draw(self):
        self.view.draw_workflow(
            self.model.current_flow_steps, self.model.disabled_lines, self.model.selected_start_idx
        )

    def handle_flow_change(self, index):
        if self.model.is_running or not 0 <= index < len(self.flow_keys):
            return
        self.view.stop_welcome_animation()
        flow = self.model.set_flow(self.flow_keys[index])
        self.view.set_flow_description(flow.get("description", ""))
        self._draw()

    def handle_node_click(self, idx):
        if not self.model.is_running:
            self.model.selected_start_idx = idx
            self.view.update_node_colors(-1, -1, idx)

    def handle_hover(self, event, idx, entering):
        if entering and not self.model.is_running:
            step = self.model.current_flow_steps[idx]
            overview = step.get("overview") or "No description"
            self.view.show_tooltip(event, f"{step.get('name', '')}\n{overview}")
        else:
            self.view.show_tooltip(event, None)

    def handle_line_cancel(self, line_idx):
        if self.model.is_running:
            return
        self.model.disabled_lines.add(line_idx)
        self._draw()

    def handle_reset_click(self):
        if self.model.is_running:
            return
        self.model.selected_start_idx = 0
        self.model.disabled_lines = set()
        self.view.clear_log()
        if self.model.current_flow_steps:
            self.view.reset_view_state()
            self._draw()

    # --- Other windows ---

    def handle_help_click(self):
        HelpView(self.root, self.model.global_config.get("manual", ""), self.view.colors)

    def handle_setting_click(self):
        if self.model.is_running:
            return
        window = SettingsView(self.root, self.view.colors, self.model.manager)
        self.root.wait_window(window)
        self._reload_settings()

    def _reload_settings(self):
        key = self.model.current_flow_key
        self.model.reload()
        self._refresh_flow_list()
        if key in self.flow_keys:
            index = self.flow_keys.index(key)
            self.view.select_flow(index)
            self.handle_flow_change(index)
        elif key is not None:  # the workflow on screen was deleted
            self.model.set_flow(None)
            self.view.select_flow(-1)
            self.view.set_flow_description("Please select a workflow...")
            self._draw()

    # --- Running ---

    def log(self, message, tag=None):
        self.view.write_log(f"[{time.strftime('%H:%M:%S')}] {message}\n", tag)

    def handle_run_click(self):
        steps = self.model.current_flow_steps
        if self.model.is_running or not steps:
            return
        python = self.model.find_python()
        if not python:
            messagebox.showerror(
                "Python not found", "Open Settings and choose the python.exe that should run the scripts."
            )
            return
        saved = self.model.saved_python_path
        if saved and not os.path.isfile(os.path.join(self.model.manager.app_dir, saved)):
            self.log(f"The Python path in Settings was not found. Using {python}")

        self.model.is_running = True
        self.current_step_index = -1
        self.active_line_idx = -1
        self.view.set_running(True)
        self.runner = runner.WorkflowRunner(
            python, self.model.manager.app_dir, lambda *event: self.events.put(event)
        )
        threading.Thread(
            target=self.runner.run,
            args=(list(steps), self.model.selected_start_idx, set(self.model.disabled_lines)),
            daemon=True,
        ).start()
        self.trigger_animation()
        self._poll_events()

    def _poll_events(self):
        while True:
            try:
                name, *data = self.events.get_nowait()
            except queue.Empty:
                break
            getattr(self, f"_on_{name}")(*data)
        if self.model.is_running:
            self.root.after(POLL_MS, self._poll_events)

    def _on_step(self, index):
        start = self.model.selected_start_idx
        self.current_step_index = index
        self.active_line_idx = index - 1 if index > start else -1
        self.view.update_node_colors(index, -1, start)
        self.view.center_on_node(index)

    def _on_output(self, text):
        self.log(text)

    def _on_error(self, index, message):
        self.log(f"[ERROR] Step {index + 1} failed: {message}", "error")

    def _on_finished(self, outcome, index):
        self.model.is_running = False
        self.runner = None
        self.trigger_animation()  # puts the lines back to normal
        self.view.set_running(False)
        start = self.model.selected_start_idx
        if outcome == runner.FAILED:
            self.view.update_node_colors(-1, index, start)
            messagebox.showerror("Error", f"Step {index + 1} failed. See the log for the reason.")
            return
        self.view.update_node_colors(-1, -1, start)
        if outcome == runner.STOPPED:
            self.log(f"Stopped before step {index + 1}.")
            messagebox.showinfo("Stopped", f"The workflow stopped before step {index + 1}.")
        elif outcome == runner.CUT:
            self.log(f"Stopped before step {index + 1}: the line above it is cut.")
        else:
            self.log("Workflow complete.", "success")
            messagebox.showinfo("Complete", "The workflow finished successfully.")

    def trigger_animation(self):
        self.view.animate_lines_step(self.active_line_idx, self.model.is_running)

    def handle_stop_click(self):
        if not self.model.is_running:
            return
        self.runner.request_stop()
        self.log("Stop requested. The current step will finish first.")

    def handle_close(self):
        if self.model.is_running:
            if not messagebox.askyesno(
                "A step is still running", "Closing now ends the running script. Close anyway?"
            ):
                return
            if self.runner:  # it may have finished while the question was open
                self.runner.kill()
        self.root.destroy()
