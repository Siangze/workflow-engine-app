class Event:
    """A list of functions to call when something happens."""

    def __init__(self):
        self._listeners = []

    def connect(self, listener):
        self._listeners.append(listener)

    def emit(self, *args, **kwargs):
        for listener in self._listeners:
            listener(*args, **kwargs)


class ViewEvents:
    """Everything the view reports to the presenter."""

    def __init__(self):
        self.flow_changed = Event()     # (index in the dropdown)
        self.node_clicked = Event()     # (step index)
        self.node_hover = Event()       # (mouse event, step index, entering)
        self.run_clicked = Event()
        self.stop_clicked = Event()
        self.reset_clicked = Event()
        self.setting_clicked = Event()
        self.help_clicked = Event()
        self.line_canceled = Event()    # (line index)
        self.animation_tick = Event()
