from resource_helper import find_python
from setting import SettingsManager


class WorkflowModel:
    """Application state: saved settings, the chosen workflow and where it starts and stops."""

    def __init__(self, manager=None):
        self.manager = manager or SettingsManager()
        self.current_flow_key = None
        self.current_flow_steps = []
        self.selected_start_idx = 0
        self.disabled_lines = set()
        self.is_running = False
        self.reload()

    def reload(self):
        self.config = self.manager.load_flow_config()
        self.global_config = self.manager.load_global_config()

    @property
    def saved_python_path(self):
        return self.global_config.get("python_path", "")

    def find_python(self):
        return find_python(self.saved_python_path, self.manager.app_dir)

    def set_flow(self, flow_key):
        """Choose a workflow. Cuts and the starting step belong to one workflow, so clear them."""
        self.selected_start_idx = 0
        self.disabled_lines = set()
        flow = self.config.get(flow_key)
        self.current_flow_key = flow_key if flow else None
        self.current_flow_steps = flow.get("steps", []) if flow else []
        return flow
