"""Runs the steps of a workflow. No UI code, so it can be tested on its own."""
import locale
import os
import subprocess
import threading

from resource_helper import is_frozen

COMPLETED = "completed"
STOPPED = "stopped"
CUT = "cut"
FAILED = "failed"


def decode_output(raw):
    """Scripts are asked for UTF-8. Fall back to the Windows code page for other programs."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode(locale.getpreferredencoding(False), errors="replace")


class WorkflowRunner:
    """
    Runs one workflow. run() blocks, so call it from a worker thread.

    emit(event, *data) reports progress and is called from that worker thread:
        "step", index            a step has started
        "output", text           a line printed by the script
        "error", index, message  a step failed
        "finished", outcome, index
    """

    def __init__(self, python_path, app_dir, emit):
        self.python_path = python_path
        self.app_dir = app_dir
        self.emit = emit
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._process = None
        self._killed = False

    def request_stop(self):
        """Stop once the current step has finished."""
        self._stop.set()

    def kill(self):
        """Stop now and end the running script, including anything it started."""
        with self._lock:
            self._killed = True
            self._stop.set()
            process = self._process
            if process is None or process.poll() is not None:
                return
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            if process.poll() is None:
                process.kill()

    def run(self, steps, start=0, cut_lines=()):
        """cut_lines holds the index of each line that is cut; line i joins steps i and i+1."""
        outcome, index = COMPLETED, start
        for index in range(start, len(steps)):
            if self._stop.is_set():
                outcome = STOPPED
                break
            # The line above the starting step does not matter: the run begins below it.
            if index > start and (index - 1) in cut_lines:
                outcome = CUT
                break

            self.emit("step", index)
            try:
                self._run_step(steps[index])
            except Exception as error:
                if self._killed:
                    outcome = STOPPED
                else:
                    self.emit("error", index, str(error))
                    outcome = FAILED
                break
        self.emit("finished", outcome, index)
        return outcome

    def _run_step(self, step):
        module = step.get("module", "")
        if not module:
            raise RuntimeError("No script has been chosen for this step.")
        script = os.path.join(self.app_dir, "tasks", f"{module}.py")
        if not os.path.isfile(script):
            raise RuntimeError(f"Script not found: tasks/{module}.py")

        with self._lock:
            if self._killed:
                raise RuntimeError("Cancelled")
            self._process = subprocess.Popen(
                [self.python_path, "-u", script],
                stdin=subprocess.DEVNULL,  # input() fails at once instead of waiting unseen
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                cwd=self.app_dir,
                env=self._child_env(),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
        process = self._process
        with process.stdout:
            for raw in process.stdout:
                line = decode_output(raw).rstrip()
                if line:
                    self.emit("output", line)
        code = process.wait()
        if code != 0:
            raise RuntimeError(f"The script ended with exit code {code}.")

    @staticmethod
    def _child_env():
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        if is_frozen():
            # The packaged app points these at its own files, which would break the
            # separate Python that runs the scripts.
            for name in ("TCL_LIBRARY", "TK_LIBRARY", "TIX_LIBRARY"):
                env.pop(name, None)
            if os.name == "nt":
                import ctypes
                ctypes.windll.kernel32.SetDllDirectoryW(None)
        return env
