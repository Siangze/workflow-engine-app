# Workflow Engine

Run Python scripts in order, at the press of a button, on Windows PCs with no internet access.

Workflow Engine is a small desktop app for people who don't write code. Someone who does sets up a workflow once. After that, colleagues choose it from a list, press Start and watch each step run.

![Workflow Engine running the demo workflow](configs/app.png)

## What it does

- **Shows the workflow as a flowchart.** Steps change colour as they wait, run, finish or fail.
- **Logs what each script prints**, in any language.
- **Restarts from any step.** Fix the cause of a failure, click that step and press Start.
- **Stops when asked.** Stop takes effect once the current step finishes. Cutting the line between two steps ends the run there.
- **Needs no code to set up a workflow.** Add, reorder and describe steps in Settings, and choose the script for each one.

## Try it

You need Windows and Python 3.9 or later with Tkinter, which the standard installer includes. The app uses nothing outside the standard library.

```
git clone <this repository's URL>
cd <the folder it creates>
python main.py
```

Choose **Monthly report** and press **Start**. The demo combines three made-up CSV files and writes `samples/output/report.csv`. To see a step fail, move `branch_b.csv` out of `samples/input` and run it again.

## Use it on a PC with no internet

1. On a PC with internet, download [WinPython](https://winpython.github.io/), a portable Python. Install any packages your scripts need into it.
2. Build the app with `build.bat`, which needs PyInstaller. To use a particular Python, add its path: `build.bat C:\path\to\python.exe`.
3. Put the two folders side by side and copy them to the office PC. There is no installer to run.

   ```
   Any folder
   ├── WorkflowEngine\      from dist\
   │   ├── WorkflowEngine.exe
   │   ├── configs\
   │   ├── samples\
   │   └── tasks\
   └── WPy64-xxxxx\         WinPython
   ```

4. Open `WorkflowEngine.exe`. It finds WinPython by itself when the folders are side by side. Otherwise, choose `python.exe` in Settings.

## Write a script for it

Any Python script works. The app follows two things:

- **Printed text** goes to the log.
- **The exit code** decides the result. An unhandled error, or `sys.exit()` with a message or a number other than 0, marks the step as failed and stops the workflow.

Scripts run one at a time, each in its own process, with the app folder as the working folder. They can't ask for typed input. To pass data from one step to the next, save it to a file, as the demo scripts in `tasks/` do.

## Project structure

```
main.py               Starts the app
presenter.py          Connects the screen to the settings and the runner
runner.py             Runs the steps (no screen code)
model.py              Current workflow, starting step and cuts
setting.py            Reads and saves settings, imports scripts
resource_helper.py    Finds the app folder, icons and Python
views/                Main window
view_setting.py       Settings window
view_help.py          Manual window
configs/              Workflows, default settings and icons
tasks/                Scripts run by the workflows
samples/              Made-up data for the demo
tests/                Automated tests
build.bat             Builds the .exe
```

Settings for your own PC are saved in `configs/global_config.json`, which Git ignores.

## Run the tests

```
python -m unittest
```

This opens and closes a few windows and takes about 20 seconds.

## Limits

- Windows only.
- One workflow runs at a time, one step after another.
- If a script is still running when you close the app, it asks for confirmation first. Choosing Yes ends the script.

## Licence

[MIT](LICENSE)
