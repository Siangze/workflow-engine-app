"""Run from the project folder with:  python -m unittest"""
import gc
import os
import sys
import tempfile
import threading
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import presenter as presenter_module
import runner
import view_setting
from model import WorkflowModel
from resource_helper import find_python, get_resource_path
from setting import SettingsManager, flow_labels
from views.workflow_view import WorkflowView

OK = "print('ok')"


class TempApp(unittest.TestCase):
    """Gives each test its own app folder, so the real settings are never touched."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.manager = SettingsManager(str(self.dir))

    def steps(self, *scripts):
        """Write each script to tasks/ and return the matching steps."""
        result = []
        for number, code in enumerate(scripts, 1):
            (self.dir / "tasks" / f"s{number}.py").write_text(code, encoding="utf-8")
            result.append({"name": f"Step {number}", "module": f"s{number}", "overview": ""})
        return result


class RunnerTests(TempApp):
    def setUp(self):
        super().setUp()
        self.events = []
        self.runner = runner.WorkflowRunner(sys.executable, str(self.dir), lambda *e: self.events.append(e))

    def output(self):
        return [e[1] for e in self.events if e[0] == "output"]

    def started(self):
        return [e[1] for e in self.events if e[0] == "step"]

    def test_runs_every_step_in_order(self):
        self.assertEqual(self.runner.run(self.steps("print(1)", "print(2)", "print(3)")), runner.COMPLETED)
        self.assertEqual(self.output(), ["1", "2", "3"])

    def test_failure_ends_the_run_and_shows_the_traceback(self):
        self.assertEqual(self.runner.run(self.steps(OK, "raise ValueError('bad list')", OK)), runner.FAILED)
        self.assertEqual(self.started(), [0, 1])
        self.assertIn("ValueError: bad list", self.output())

    def test_starts_from_the_chosen_step(self):
        self.runner.run(self.steps(OK, OK, OK), start=1)
        self.assertEqual(self.started(), [1, 2])

    def test_stop_lets_the_current_step_finish(self):
        steps = self.steps("import time; time.sleep(.5); print('finished')", OK)
        threading.Timer(0.1, self.runner.request_stop).start()
        self.assertEqual(self.runner.run(steps), runner.STOPPED)
        self.assertEqual(self.output(), ["finished"])

    def test_cut_line_stops_the_run(self):
        self.assertEqual(self.runner.run(self.steps(OK, OK), cut_lines={0}), runner.CUT)
        self.assertEqual(self.started(), [0])

    def test_can_start_just_below_a_cut(self):
        self.assertEqual(self.runner.run(self.steps(OK, OK), start=1, cut_lines={0}), runner.COMPLETED)
        self.assertEqual(self.started(), [1])

    def test_any_language_is_logged_correctly(self):
        self.assertEqual(self.runner.run(self.steps("print('café 完成 £5')")), runner.COMPLETED)
        self.assertEqual(self.output(), ["café 完成 £5"])

    def test_input_fails_instead_of_hanging(self):
        self.assertEqual(self.runner.run(self.steps("input('Name? ')")), runner.FAILED)

    def test_missing_script_is_explained(self):
        self.runner.run([{"name": "x", "module": "nope"}])
        self.assertIn(("error", 0, "Script not found: tasks/nope.py"), self.events)

    def test_kill_ends_the_script_and_what_it_started(self):
        child = "import time; time.sleep(3); open('orphan.txt', 'w').close()"
        steps = self.steps(f"import subprocess, sys; print('up'); subprocess.run([sys.executable, '-c', {child!r}])")
        thread = threading.Thread(target=self.runner.run, args=(steps,))
        thread.start()
        while not self.output():
            time.sleep(0.02)
        time.sleep(0.5)
        self.runner.kill()
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(self.events[-1][:2], ("finished", runner.STOPPED))
        time.sleep(3)
        self.assertFalse((self.dir / "orphan.txt").exists())


class SettingsTests(TempApp):
    def test_import_does_not_overwrite_without_permission(self):
        self.steps("print('original')")
        other = self.dir / "s1.py"
        other.write_text("print('other')", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            self.manager.import_script(str(other))
        target = self.dir / "tasks" / "s1.py"
        self.assertEqual(target.read_text(encoding="utf-8"), "print('original')")
        self.manager.import_script(str(other), overwrite=True)
        self.assertEqual(target.read_text(encoding="utf-8"), "print('other')")

    def test_unreadable_config_is_kept(self):
        path = Path(self.manager.flow_config_path)
        path.write_text('{"a": oops', encoding="utf-8")
        with mock.patch("builtins.print"):
            self.assertEqual(self.manager.load_flow_config(), {})
        self.manager.save_flow_config({})
        self.assertEqual(Path(str(path) + ".broken").read_text(encoding="utf-8"), '{"a": oops')

    def test_labels_use_titles_and_stay_unique(self):
        config = {"a": {"title": "Report"}, "b": {"title": "Report"}, "c": {"title": ""}, "d": {"title": "Scans"}}
        self.assertEqual([label for label, _ in flow_labels(config)], ["Report (a)", "Report (b)", "c", "Scans"])

    def test_finds_winpython_next_to_the_app(self):
        app = self.dir / "WorkflowEngine"
        python = self.dir / "WPy64-312101" / "python" / "python.exe"
        python.parent.mkdir(parents=True)
        python.touch()
        self.assertEqual(find_python("", str(app)), str(python))
        self.assertEqual(find_python("Z:/moved/python.exe", str(app)), str(python))
        self.assertEqual(find_python(sys.executable, str(app)), os.path.normpath(sys.executable))

    def test_icons_do_not_depend_on_the_start_folder(self):
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(tempfile.gettempdir())
        self.assertTrue(os.path.isfile(get_resource_path("configs/icon.png")))


class AppTests(TempApp):
    """Drives the real window with the message boxes replaced."""

    def setUp(self):
        super().setUp()
        steps = self.steps("import time; time.sleep(.4); print('one')", "print('two')", "print('three')")
        self.manager.save_flow_config({
            "a": {"title": "Flow A", "description": "", "steps": steps},
            "b": {"title": "Flow B", "description": "", "steps": steps},
        })
        self.manager.save_global_config({"python_path": sys.executable})
        try:
            self.root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"No display: {error}")
        gc.disable()
        self.root.withdraw()
        self.addCleanup(self._close)
        self.errors = []
        self.root.report_callback_exception = lambda kind, value, trace: self.errors.append(value)
        self.boxes = mock.Mock()
        for module in (presenter_module, view_setting):
            patcher = mock.patch.object(module, "messagebox", self.boxes)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.view = WorkflowView(self.root)
        self.model = WorkflowModel(self.manager)
        self.app = presenter_module.WorkflowPresenter(self.root)
        self.app.init_app(self.model, self.view)

    def _cancel_timers(self):
        for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
            self.root.tk.call("after", "cancel", job)

    def _close(self):
        try:
            self._cancel_timers()
            for window in self.root.winfo_children():
                if isinstance(window, tk.Toplevel):
                    window.destroy()  # releases its grab, which later tests need
            self.root.destroy()
        except tk.TclError:
            pass  # closed by the test
        # Tk objects must be freed on this thread, not by a later test's worker.
        self.root = self.view = self.model = self.app = None
        gc.collect()
        gc.enable()

    def wait(self, seconds):
        self.root.after(int(seconds * 1000), self.root.quit)
        self.root.mainloop()

    def run_to_end(self, limit=15):
        self.app.handle_run_click()
        end = time.time() + limit
        while self.model.is_running and time.time() < end:
            self.wait(0.05)
        self.assertFalse(self.model.is_running)
        self.assertEqual(self.errors, [])

    def log(self):
        return self.view.log.text_area.get("1.0", "end")

    def settings(self):
        return view_setting.SettingsView(self.root, self.view.colors, self.manager)

    def test_complete_run(self):
        self.app.handle_flow_change(0)
        self.run_to_end()
        self.assertIn("three", self.log())
        self.assertEqual(str(self.view.sidebar.btn_run["state"]), "normal")

    def test_stop_then_start_again(self):
        self.app.handle_flow_change(0)
        self.root.after(150, self.app.handle_stop_click)
        self.run_to_end()
        self.assertNotIn("two", self.log())
        self.run_to_end()
        self.assertIn("three", self.log())

    def test_cuts_stay_with_their_workflow(self):
        self.app.handle_flow_change(0)
        self.app.handle_line_cancel(0)
        self.app.handle_flow_change(1)
        self.run_to_end()
        self.assertIn("three", self.log())

    def test_run_with_a_cut_line(self):
        self.app.handle_flow_change(0)
        self.app.handle_line_cancel(1)
        self.run_to_end()
        self.assertIn("two", self.log())
        self.assertNotIn("three", self.log())

    def test_settings_and_workflow_are_locked_while_running(self):
        self.app.handle_flow_change(0)
        self.root.after(100, self.app.handle_setting_click)
        self.root.after(120, lambda: self.app.handle_flow_change(1))
        self.run_to_end()
        self.assertEqual(self.model.current_flow_key, "a")
        self.assertIn("three", self.log())

    def test_closing_while_running(self):
        self.app.handle_flow_change(0)
        self.app.handle_run_click()
        self.wait(0.2)
        self.boxes.askyesno.return_value = False
        self.app.handle_close()
        self.assertTrue(self.root.winfo_exists())
        self.boxes.askyesno.return_value = True
        active = self.app.runner
        self._cancel_timers()
        self.app.handle_close()
        self.assertTrue(active._killed)

    def test_deleted_workflow_is_gone_from_disk(self):
        window = self.settings()
        window.combo_flows.current(1)
        window._on_flow_selected()
        window._delete_current_flow()
        self.assertEqual(list(self.manager.load_flow_config()), ["a"])

    def test_reorder_edit_and_save(self):
        window = self.settings()
        window.combo_flows.current(0)
        window._on_flow_selected()
        window._move_step(1)
        window.var_step_name.set("Renamed")
        window._save_flows()
        names = [s["name"] for s in self.manager.load_flow_config()["a"]["steps"]]
        self.assertEqual(names, ["Step 2", "Renamed", "Step 3"])

    def test_unsaved_changes_are_offered_on_close(self):
        window = self.settings()
        window._on_close()
        self.boxes.askyesnocancel.assert_not_called()
        window = self.settings()
        window.combo_flows.current(0)
        window._on_flow_selected()
        window.var_flow_title.set("New title")
        self.boxes.askyesnocancel.return_value = None
        window._on_close()
        self.assertTrue(window.winfo_exists())
        self.boxes.askyesnocancel.return_value = True
        window._on_close()
        self.assertEqual(self.manager.load_flow_config()["a"]["title"], "New title")

    def test_deleting_the_open_workflow_clears_the_screen(self):
        self.app.handle_flow_change(1)
        self.manager.save_flow_config({"a": self.model.config["a"]})
        self.app._reload_settings()
        self.assertEqual(self.model.current_flow_steps, [])
        self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
