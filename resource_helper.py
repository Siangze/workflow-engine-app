import glob
import os
import shutil
import sys


def is_frozen():
    """True when running as the packaged .exe."""
    return bool(getattr(sys, "frozen", False))


def get_app_dir():
    """Folder that holds configs/ and tasks/, wherever the app is started from."""
    if is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(relative_path):
    """Absolute path of an icon. The packaged app keeps icons in its internal folder."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, "internal", os.path.basename(relative_path))
    return os.path.normpath(os.path.join(get_app_dir(), relative_path))


def find_python(configured="", app_dir=None):
    """
    Choose the python.exe that runs the scripts. Returns None if there is none.

    Order: the path saved in Settings, a WinPython folder inside or next to the
    app folder, the Python running this app, then Python on PATH.
    """
    app_dir = app_dir or get_app_dir()
    if configured:
        path = os.path.join(app_dir, configured)  # an absolute path is kept as it is
        if os.path.isfile(path):
            return os.path.normpath(path)

    for folder in (app_dir, os.path.dirname(app_dir)):
        pattern = os.path.join(glob.escape(folder), "WPy*", "python*", "python.exe")
        matches = sorted(glob.glob(pattern))
        if matches:
            return matches[-1]

    if not is_frozen():
        return sys.executable

    on_path = shutil.which("python")
    # Windows ships a placeholder python.exe that only opens the Microsoft Store.
    if on_path and "WindowsApps" not in on_path:
        return on_path
    return None
