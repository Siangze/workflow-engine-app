import tkinter as tk

from model import WorkflowModel
from presenter import WorkflowPresenter
from resource_helper import get_resource_path
from views.workflow_view import WorkflowView


def main():
    root = tk.Tk()
    root.title("Workflow Engine")
    root.iconphoto(True, tk.PhotoImage(file=get_resource_path("configs/app_icon.png")))
    root.geometry("1100x750")

    presenter = WorkflowPresenter(root)
    presenter.init_app(WorkflowModel(), WorkflowView(root))
    root.mainloop()


if __name__ == "__main__":
    main()
