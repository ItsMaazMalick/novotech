# DevOps-Style Automation Engine

A Python-based automation engine that runs scheduled tasks, monitors folders for file changes, sends email notifications, and logs all activity — all configurable via a JSON file with zero code changes.

---

## What Does This Project Do?

This system can:

- **Run tasks automatically** on a schedule (every 10 minutes, daily at 9 AM, etc.)
- **Watch a folder** for new files and react instantly
- **Send emails** when tasks complete or fail (using Gmail SMTP)
- **Generate reports** and log all activity to a file

---

## Project Structure

```
automation-engine/
├── main.py                    ← Start here! Main entry point
├── .env                       ← Your email credentials (edit this!)
├── requirements.txt           ← Python libraries needed
│
├── cli/
│   └── commands.py            ← All terminal commands (list, run, test-email, etc.)
│
├── scheduler/
│   └── task_scheduler.py      ← Runs tasks on a timer (background thread)
│
├── tasks/
│   ├── email_task.py          ← Sends emails as a task
│   ├── file_processor.py      ← Processes files and generates reports
│   └── log_report.py          ← Emails a summary of log activity
│
├── config/
│   ├── config_loader.py       ← Reads and validates the config file
│   └── tasks_config.json      ← Define your tasks here (edit this!)
│
├── utils/
│   ├── logger.py              ← Writes logs to terminal and file
│   └── email_sender.py        ← Sends emails via Gmail SMTP
│
├── monitor/
│   └── file_monitor.py        ← Watches folders for file changes
│
├── logs/                      ← Log files are saved here
└── watched_folder/            ← Drop files here to trigger file tasks
```

---

## Setup Instructions (Step-by-Step for Beginners)

### Step 1: Make sure Python is installed

Open your terminal and type:
```bash
python --version
```
You should see something like `Python 3.10.0` or higher. If not, download Python from python.org.

---

### Step 2: Create a virtual environment (optional but recommended)

A virtual environment keeps project dependencies separate from other projects.

```bash
# Create the virtual environment
python -m venv venv

# Activate it (Linux/Mac)
source venv/bin/activate

# Activate it (Windows)
venv\Scripts\activate
```

You'll see `(venv)` at the start of your terminal prompt. That means it's active.

---

### Step 3: Install required libraries

```bash
pip install -r requirements.txt
```

This installs: `schedule`, `watchdog`, `python-dotenv`, `PyYAML`

---

### Step 4: Configure your email

Open the `.env` file in any text editor and fill in your details:

```env
EMAIL_SENDER=your_email@gmail.com
EMAIL_PASSWORD=your_16_char_app_password
EMAIL_RECEIVER=where_to_send@gmail.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
```

#### How to get a Gmail App Password:

> **Important:** You need a Gmail **App Password**, NOT your regular Gmail password.
> Google blocks "less secure" login attempts, so you need a special app password.

1. Go to [myaccount.google.com](https://myaccount.google.com)
2. Click **Security** in the left sidebar
3. Enable **2-Step Verification** (required)
4. Search for **App Passwords**
5. Select **Mail** as app, **Other** as device, type "AutomationEngine"
6. Click **Generate** — copy the 16-character password
7. Paste it into `.env` as `EMAIL_PASSWORD`

---

### Step 5: Test your email setup

```bash
python main.py test-email
```

If everything is correct, you'll receive a test email. If not, the error message will tell you what to fix.

---

### Step 6: Start the engine!

```bash
python main.py start
```

The engine will start running. You'll see tasks listed in the terminal.
Press **Ctrl+C** to stop it.

---

## Available Commands

| Command | What it does |
|---------|-------------|
| `python main.py start` | Start the automation engine |
| `python main.py start -c myconfig.json` | Start with a custom config file |
| `python main.py start --no-monitor` | Start without file monitoring |
| `python main.py status` | Show recent activity from logs |
| `python main.py list` | List all configured tasks |
| `python main.py test-email` | Send a test email to verify setup |
| `python main.py test-email --to other@gmail.com` | Test email to specific address |
| `python main.py run "Daily Morning Report"` | Run a specific task right now |
| `python main.py logs` | Show last 20 log lines |
| `python main.py logs -n 50` | Show last 50 log lines |
| `python main.py --help` | Show all commands |

---

## Config File Format

The file `config/tasks_config.json` defines all your tasks. Each task is one entry in the `tasks` array.

### Task Structure

```json
{
  "name": "Task Name",
  "type": "email | file_processor | log_report | file_watch",
  "enabled": true,
  "schedule": "interval | daily | file_watch",
  "interval_minutes": 10,
  "time": "09:00",
  "notify_on_complete": true,
  "notify_on_failure": true
}
```

### Schedule Types

| Schedule | Meaning | Required Extra Fields |
|----------|---------|----------------------|
| `"interval"` | Run every X minutes | `"interval_minutes": 10` |
| `"daily"` | Run once per day at a time | `"time": "09:00"` |
| `"file_watch"` | Watch a folder for new files | `"watch_directory": "watched_folder"` |

### Task Types

| Type | What it does |
|------|-------------|
| `"email"` | Sends an email with a custom subject and body |
| `"file_processor"` | Scans a folder, processes files, emails report |
| `"log_report"` | Emails a summary of the log file |
| `"file_watch"` | Watches a folder and notifies on new files |

### Example: Send email every 30 minutes

```json
{
  "name": "Status Check Email",
  "type": "email",
  "enabled": true,
  "schedule": "interval",
  "interval_minutes": 30,
  "subject": "System Status OK",
  "body": "The automation engine is running smoothly.",
  "notify_on_failure": true
}
```

### Example: Daily report at 8 AM

```json
{
  "name": "Morning Report",
  "type": "email",
  "enabled": true,
  "schedule": "daily",
  "time": "08:00",
  "subject": "Good Morning! Daily Summary",
  "body": "All systems running. Have a great day!",
  "notify_on_failure": true
}
```

### Example: Watch a folder for new files

```json
{
  "name": "Inbox Watcher",
  "type": "file_watch",
  "enabled": true,
  "schedule": "file_watch",
  "watch_directory": "watched_folder",
  "notify_on_complete": true,
  "notify_on_failure": true
}
```

---

## How to Disable a Task (Without Deleting It)

Set `"enabled": false` in the task:

```json
{
  "name": "Some Task",
  "enabled": false,
  ...
}
```

---

## Troubleshooting

### "Email authentication failed"
- Make sure you're using an **App Password**, not your real Gmail password
- Check EMAIL_SENDER in `.env` — must be your full Gmail address
- Make sure 2-Step Verification is enabled on your Google account

### "Config file not found"
- Make sure `config/tasks_config.json` exists
- Run from the project root directory: `cd automation_engine && python main.py start`

### "Module not found" error
- Run `pip install -r requirements.txt`
- Make sure your virtual environment is activated

### No tasks running
- Check `config/tasks_config.json` — make sure tasks have `"enabled": true`
- Run `python main.py list` to see what tasks are loaded

---

## Log File

All activity is logged to `logs/automation.log`. You can view it with:

```bash
python main.py logs
python main.py logs -n 100   # Show last 100 lines
```

Or open the file directly in any text editor.

---

## Adding a New Task Type (For Advanced Users)

1. Create a new file in `tasks/`, e.g., `tasks/my_custom_task.py`
2. Define a function `run_my_custom_task(task: dict) -> bool`
3. In `scheduler/task_scheduler.py`, add a new `elif` in `_execute_task()`:
   ```python
   elif task_type == "my_custom":
       from tasks.my_custom_task import run_my_custom_task
       success = run_my_custom_task(task)
   ```
4. Add your task to `config/tasks_config.json` with `"type": "my_custom"`

---

## Evaluation Checklist

- [x] CLI with start, stop (Ctrl+C), status, list, run, logs commands
- [x] JSON config-based workflow system
- [x] Task scheduler with interval and daily scheduling
- [x] File monitoring system (watchdog + polling fallback)
- [x] Logging system with timestamps, file + console output
- [x] Email notifications via Gmail SMTP
- [x] Modular architecture (cli/, scheduler/, tasks/, config/, utils/, monitor/)
- [x] Error handling and graceful failure reporting
- [x] Extensible task type system

---

*Built for Python Core Engineering Project — Novotech Training*
