# AIO scheduled collection on Windows

This guide schedules the AIO public-data collector on your own Windows computer.

## What it does

The task runs `src/aio_scheduled_collector.py`. It requests the same connected public datasets used by the AIO Data Storage page and writes each attempt into the SQLite database at `data/aio_platform.db`. It uses up to three attempts for each dataset and waits between retries. The result log is written to `logs/aio_scheduled_collector.log`.

A provider may still return an empty result after retries. The collector records that outcome as an EMPTY run; it does not invent replacement data.

## Before scheduling

1. Download or clone the latest `jeevanpj/ALL_IN_ONE` repository to your Windows computer.
2. Open PowerShell in the project folder.
3. Make sure the project's Python environment has the packages installed:

   ```powershell
   pip install -r requirements.txt
   ```

4. Run one manual test:

   ```powershell
   .\run_aio_collection.bat
   ```

5. Confirm that the command reports a collection summary and that `logs\aio_scheduled_collector.log` is created.

If you use a virtual environment named `.venv`, the batch file uses its Python automatically. Otherwise it uses the Python 3.11 launcher (`py -3.11`).

## Create a daily task

1. Open **Task Scheduler** from the Windows Start menu.
2. Choose **Create Basic Task**.
3. Name it `ALL IN ONE - Daily Data Collection`.
4. Choose **Daily** and select a convenient time, for example 7:00 AM.
5. Choose **Start a program**.
6. For **Program/script**, browse to the project's `run_aio_collection.bat`.
7. Finish the wizard.
8. Open the task's **Properties** and, under **Conditions**, decide whether to allow it to start only when the computer is on AC power. Under **Settings**, enable running the task as soon as possible after a scheduled start is missed.

The computer must be powered on, awake and connected to the internet at the scheduled time. A task cannot collect data while the computer is shut down. If sleep prevents the task from starting, adjust the Windows power/sleep settings or Task Scheduler wake options.

## Verify a run

- Open `logs\aio_scheduled_collector.log` and check the latest timestamp and summary.
- Open the AIO app's **Data Storage** page and refresh it to inspect new collection runs and the data-quality report.
- Remember that the app currently uses a local SQLite file. The database on your PC is separate from the temporary filesystem used by Streamlit Community Cloud; scheduled runs on your PC do not automatically update the cloud app's database.

## Important provider notes

The collector respects the same public connector coverage and limitations as the dashboard. Provider outages, quotas, changing data availability and terms can affect results. Retries are limited and are not a guarantee that a provider will respond. Do not set an unnecessarily frequent schedule; daily is a sensible starting point for this mixed collection.
