import copy
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, simpledialog, ttk

from setting import flow_labels
from views.base_view import BaseView

FONT = (BaseView.FONT, 14)


class SettingsView(tk.Toplevel):
    """Edits a copy of the settings. Nothing is written until Save or Delete Workflow."""

    def __init__(self, parent, colors, manager):
        super().__init__(parent)
        self.title("Settings")
        self.geometry("1200x800")
        self.configure(bg=colors["bg"])
        self.colors = colors
        self.manager = manager

        self.global_config = manager.load_global_config()
        self.flow_config = manager.load_flow_config()
        self.saved_flow_config = copy.deepcopy(self.flow_config)

        self.flow_keys = []
        self.current_flow_key = None
        self.current_steps = []
        self.is_loading = False  # True while fields are filled in, so that is not treated as typing

        self._setup_styles()
        self.notebook = ttk.Notebook(self, style="Setting.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=20, pady=20)
        self._setup_flow_tab()
        self._setup_global_tab()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.transient(parent)
        self.grab_set()

    def _setup_styles(self):
        style = ttk.Style()
        bg, fg = self.colors["bg"], self.colors["text"]
        style.configure("Setting.TNotebook", background=bg)
        style.configure("TNotebook.Tab", font=FONT + ("bold",), padding=[10, 5])
        style.configure("Setting.TLabel", background=bg, foreground=fg, font=FONT)
        style.configure("Setting.TLabelframe", background=bg)
        style.configure("Setting.TLabelframe.Label", font=FONT + ("bold",), background=bg, foreground=fg)

    # --- General tab ---

    def _setup_global_tab(self):
        frame = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(frame, text="General")

        path_frame = ttk.Frame(frame)
        path_frame.pack(fill="x", pady=(0, 20))
        ttk.Label(
            path_frame, text="Python that runs the scripts (leave empty to find it automatically):",
            style="Setting.TLabel"
        ).grid(row=0, column=0, sticky="w", pady=(0, 5))
        self.var_python_path = tk.StringVar(value=self.global_config.get("python_path", ""))
        ttk.Entry(path_frame, textvariable=self.var_python_path, font=FONT, width=70).grid(
            row=1, column=0, sticky="ew", padx=(0, 10)
        )
        self._button(path_frame, "🔎 Browse", self._browse_python_path).grid(row=1, column=1, sticky="w")

        ttk.Button(frame, text="💾 Save", command=self._save_global, style="big_Button.TButton").pack(
            side="bottom", anchor="e"
        )
        ttk.Label(frame, text="Manual:", style="Setting.TLabel").pack(anchor="w", pady=(0, 5))
        self.manual_editor = scrolledtext.ScrolledText(
            frame, height=10, font=FONT, bg="#FFFFFF", fg=self.colors["text"], padx=10, pady=10, wrap="word"
        )
        self.manual_editor.pack(fill="both", expand=True, pady=(0, 20))
        self.manual_editor.insert(tk.END, self.global_config.get("manual", ""))

    def _browse_python_path(self):
        path = filedialog.askopenfilename(
            parent=self, title="Choose python.exe", filetypes=[("Python", "python.exe"), ("All files", "*.*")]
        )
        if path:
            self.var_python_path.set(path)

    def _edited_global_config(self):
        return {
            **self.global_config,
            "python_path": self.var_python_path.get().strip(),
            "manual": self.manual_editor.get("1.0", "end-1c"),
        }

    def _save_global(self, quiet=False):
        edited = self._edited_global_config()
        if not self.manager.save_global_config(edited):
            messagebox.showerror("Error", "The settings could not be saved.", parent=self)
            return False
        self.global_config = edited
        if not quiet:
            messagebox.showinfo("Saved", "The general settings have been saved.", parent=self)
        return True

    # --- Workflows tab ---

    @staticmethod
    def _button(parent, text, command):
        return ttk.Button(parent, text=text, command=command, style="small_Button.TButton")

    def _setup_flow_tab(self):
        main = ttk.Frame(self.notebook, padding=20)
        self.notebook.add(main, text="Workflows")

        top_bar = ttk.Frame(main)
        top_bar.pack(fill="x", pady=(0, 20))
        ttk.Label(top_bar, text="Workflow:", style="Setting.TLabel").pack(side="left", padx=(0, 10))
        self.combo_flows = ttk.Combobox(top_bar, state="readonly", font=FONT, width=30)
        self.combo_flows.pack(side="left", padx=(0, 10))
        self.combo_flows.bind("<<ComboboxSelected>>", self._on_flow_selected)
        self._button(top_bar, "➕ Add Workflow", self._add_new_flow).pack(side="left", padx=5)
        self._button(top_bar, "➖ Delete Workflow", self._delete_current_flow).pack(side="left", padx=5)

        info = ttk.LabelFrame(main, text="Details", padding=10, style="Setting.TLabelframe")
        info.pack(fill="x", pady=(0, 10))
        self.var_flow_title = self._field(info, 0, "Title:", 40, self._sync_flow_data)[0]
        self.var_flow_desc = self._field(info, 1, "Description:", 60, self._sync_flow_data)[0]

        steps = ttk.LabelFrame(main, text="Steps", padding=10, style="Setting.TLabelframe")
        steps.pack(fill="both", expand=True)
        self.steps_listbox = tk.Listbox(steps, width=30, height=15, font=FONT, exportselection=False)
        self.steps_listbox.pack(side="left", fill="y", padx=(0, 20))
        self.steps_listbox.bind("<<ListboxSelect>>", self._on_step_selected)

        edit = ttk.Frame(steps)
        edit.pack(side="left", fill="both", expand=True)
        buttons = ttk.Frame(edit)
        buttons.pack(fill="x", pady=(0, 10))
        for text, command in (
            ("➕ Add Step", self._add_step),
            ("➖ Delete Step", self._delete_step),
            ("▲ Up", lambda: self._move_step(-1)),
            ("▼ Down", lambda: self._move_step(1)),
        ):
            self._button(buttons, text, command).pack(side="left", padx=2)
        ttk.Button(buttons, text="💾 Save", command=self._save_flows, style="big_Button.TButton").pack(side="right")

        grid = ttk.Frame(edit)
        grid.pack(fill="x")
        self.var_step_name = self._field(grid, 0, "Name:", 30, self._sync_step_data)[0]
        self.var_step_module, entry = self._field(grid, 1, "Script:", 30, self._sync_step_data)
        entry.config(state="readonly")
        self._button(grid, "🔎 Browse", self._browse_script).grid(row=1, column=2, padx=2)
        self.var_step_overview, entry = self._field(grid, 2, "Description:", 45, self._sync_step_data)
        entry.grid(columnspan=2)

        self._refresh_flow_list()

    @staticmethod
    def _field(parent, row, label, width, on_change):
        ttk.Label(parent, text=label, font=FONT).grid(row=row, column=0, sticky="w")
        variable = tk.StringVar()
        variable.trace_add("write", on_change)
        entry = ttk.Entry(parent, textvariable=variable, width=width, font=FONT)
        entry.grid(row=row, column=1, sticky="w", padx=5, pady=5)
        return variable, entry

    def _refresh_flow_list(self):
        """Show the current workflow again, or an empty form if there is none."""
        labels = flow_labels(self.flow_config)
        self.flow_keys = [key for _, key in labels]
        self.combo_flows["values"] = [label for label, _ in labels]
        if self.current_flow_key in self.flow_keys:
            self.combo_flows.current(self.flow_keys.index(self.current_flow_key))
        else:
            self.current_flow_key = None
            self.combo_flows.set("")
        self._load_flow()

    def _on_flow_selected(self, event=None):
        self.current_flow_key = self.flow_keys[self.combo_flows.current()]
        self.combo_flows.selection_clear()
        self._refresh_flow_list()  # also shows titles edited since the list was last filled

    def _load_flow(self):
        flow = self.flow_config.get(self.current_flow_key, {})
        self.is_loading = True
        try:
            self.var_flow_title.set(flow.get("title", ""))
            self.var_flow_desc.set(flow.get("description", ""))
        finally:
            self.is_loading = False
        self.current_steps = flow.setdefault("steps", [])
        self._show_steps(0 if self.current_steps else None)

    def _show_steps(self, selected=None):
        self.steps_listbox.delete(0, tk.END)
        for step in self.current_steps:
            self.steps_listbox.insert(tk.END, step.get("name", "Unnamed"))
        if selected is not None:
            self.steps_listbox.selection_set(selected)
            self.steps_listbox.see(selected)
        self._on_step_selected()

    def _selected_step(self):
        selection = self.steps_listbox.curselection()
        return selection[0] if selection else None

    def _on_step_selected(self, event=None):
        idx = self._selected_step()
        step = self.current_steps[idx] if idx is not None else {}
        self.is_loading = True
        try:
            self.var_step_name.set(step.get("name", ""))
            self.var_step_module.set(step.get("module", ""))
            self.var_step_overview.set(step.get("overview", ""))
        finally:
            self.is_loading = False

    def _sync_flow_data(self, *args):
        if self.is_loading or not self.current_flow_key:
            return
        flow = self.flow_config[self.current_flow_key]
        flow["title"] = self.var_flow_title.get()
        flow["description"] = self.var_flow_desc.get()

    def _sync_step_data(self, *args):
        idx = self._selected_step()
        if self.is_loading or idx is None:
            return
        step = self.current_steps[idx]
        step["module"] = self.var_step_module.get()
        step["overview"] = self.var_step_overview.get()
        if step.get("name") != self.var_step_name.get():
            step["name"] = self.var_step_name.get()
            self.steps_listbox.delete(idx)
            self.steps_listbox.insert(idx, step["name"])
            self.steps_listbox.selection_set(idx)

    def _add_new_flow(self):
        name = simpledialog.askstring("Add Workflow", "Name of the new workflow:", parent=self)
        name = (name or "").strip()
        if not name:
            return
        if name in self.flow_config:
            messagebox.showerror("Error", "A workflow with this name already exists.", parent=self)
            return
        self.flow_config[name] = {"title": name, "description": "", "steps": []}
        self.current_flow_key = name
        self._refresh_flow_list()

    def _delete_current_flow(self):
        key = self.current_flow_key
        if not key:
            return
        title = self.flow_config[key].get("title") or key
        if not messagebox.askyesno(
            "Delete Workflow", f"Delete '{title}' now? This cannot be undone.\nIts scripts stay in the tasks folder.",
            parent=self
        ):
            return
        # Written straight away, without also saving unfinished edits to other workflows.
        remaining = {k: v for k, v in self.saved_flow_config.items() if k != key}
        if remaining != self.saved_flow_config and not self.manager.save_flow_config(remaining):
            messagebox.showerror("Error", "The workflow could not be deleted.", parent=self)
            return
        self.saved_flow_config = remaining
        del self.flow_config[key]
        self.current_flow_key = None
        self._refresh_flow_list()

    def _add_step(self):
        if not self.current_flow_key:
            messagebox.showwarning("Add Step", "Choose or add a workflow first.", parent=self)
            return
        self.current_steps.append({"name": "New Step", "module": "", "overview": ""})
        self._show_steps(len(self.current_steps) - 1)

    def _delete_step(self):
        idx = self._selected_step()
        if idx is None:
            return
        del self.current_steps[idx]
        self._show_steps(min(idx, len(self.current_steps) - 1) if self.current_steps else None)

    def _move_step(self, offset):
        idx = self._selected_step()
        if idx is None or not 0 <= idx + offset < len(self.current_steps):
            return
        steps = self.current_steps
        steps[idx], steps[idx + offset] = steps[idx + offset], steps[idx]
        self._show_steps(idx + offset)

    def _browse_script(self):
        if self._selected_step() is None:
            messagebox.showwarning("Choose Script", "Select a step on the left first.", parent=self)
            return
        path = filedialog.askopenfilename(
            parent=self, title="Choose a Python script", filetypes=[("Python files", "*.py")]
        )
        if path:
            self._import_script(path)

    def _import_script(self, path):
        try:
            module = self.manager.import_script(path)
        except FileExistsError as error:
            if not messagebox.askyesno(
                "Replace Script?",
                f"The tasks folder already has a different script called {error}.\n"
                "Replacing it changes every step that uses it. Replace it?",
                icon="warning", default="no", parent=self
            ):
                return
            try:
                module = self.manager.import_script(path, overwrite=True)
            except OSError as error:
                messagebox.showerror("Import Failed", str(error), parent=self)
                return
        except (OSError, ValueError) as error:
            messagebox.showerror("Import Failed", str(error), parent=self)
            return
        self.var_step_module.set(module)

    def _save_flows(self, quiet=False):
        if not self.manager.save_flow_config(self.flow_config):
            messagebox.showerror("Error", "The workflows could not be saved.", parent=self)
            return False
        self.saved_flow_config = copy.deepcopy(self.flow_config)
        if not quiet:
            selected = self._selected_step()
            self._refresh_flow_list()
            if selected is not None:
                self._show_steps(selected)
            messagebox.showinfo("Saved", "The workflows have been saved.", parent=self)
        return True

    # --- Closing ---

    def _on_close(self):
        flows_changed = self.flow_config != self.saved_flow_config
        global_changed = self._edited_global_config() != {"python_path": "", "manual": "", **self.global_config}
        if flows_changed or global_changed:
            answer = messagebox.askyesnocancel("Unsaved Changes", "Save your changes before closing?", parent=self)
            if answer is None:
                return
            if answer and not (
                (not flows_changed or self._save_flows(quiet=True))
                and (not global_changed or self._save_global(quiet=True))
            ):
                return
        self.destroy()
