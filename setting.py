import filecmp
import json
import os
import shutil

from resource_helper import get_app_dir


def flow_labels(config):
    """Return [(label, key)] for a dropdown: titles, with the key added to tell duplicates apart."""
    titles = {key: (flow.get("title") or "").strip() or key for key, flow in config.items()}
    names = list(titles.values())
    return [(t if names.count(t) == 1 else f"{t} ({key})", key) for key, t in titles.items()]


class SettingsManager:
    """Reads and writes the files in configs/ and copies scripts into tasks/."""

    def __init__(self, app_dir=None):
        self.app_dir = app_dir or get_app_dir()
        configs = os.path.join(self.app_dir, "configs")
        self.flow_config_path = os.path.join(configs, "config.json")
        self.default_config_path = os.path.join(configs, "global_config.default.json")
        # Holds a path from this PC, so it is kept out of Git.
        self.global_config_path = os.path.join(configs, "global_config.json")
        self.tasks_dir = os.path.join(self.app_dir, "tasks")
        os.makedirs(configs, exist_ok=True)
        os.makedirs(self.tasks_dir, exist_ok=True)

    def load_global_config(self):
        return {**self._read(self.default_config_path), **self._read(self.global_config_path)}

    def save_global_config(self, data):
        return self._write(self.global_config_path, data)

    def load_flow_config(self):
        return self._read(self.flow_config_path)

    def save_flow_config(self, data):
        return self._write(self.flow_config_path, data)

    @staticmethod
    def _read(path):
        if not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object")
            return data
        except (OSError, ValueError) as error:
            print(f"Could not read {path}: {error}")
            # Keep a copy, so that saving later cannot wipe out work that a typo made unreadable.
            try:
                shutil.copy2(path, path + ".broken")
            except OSError:
                pass
            return {}

    @staticmethod
    def _write(path, data):
        temp = path + ".tmp"
        try:
            with open(temp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(temp, path)  # the old file stays intact if writing fails
            return True
        except (OSError, TypeError, ValueError) as error:
            print(f"Could not save {path}: {error}")
            return False

    def import_script(self, source_path, overwrite=False):
        """
        Copy a script into tasks/ and return its module name.
        Raises FileExistsError if a different script already has that name.
        """
        filename = os.path.basename(source_path)
        module, extension = os.path.splitext(filename)
        if extension.lower() != ".py":
            raise ValueError("Only .py files are supported.")
        target = os.path.join(self.tasks_dir, module + ".py")
        if os.path.exists(target):
            if os.path.samefile(source_path, target) or filecmp.cmp(source_path, target, shallow=False):
                return module
            if not overwrite:
                raise FileExistsError(filename)
        shutil.copy2(source_path, target)
        return module
