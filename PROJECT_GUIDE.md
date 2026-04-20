# Project Guide — DevOps-Style Automation Engine

This guide explains everything about this project from scratch.
No prior programming knowledge is needed to understand this.

---

## What is this project?

This is a **Python Automation Engine**. It is a program that runs on your computer and automatically does repetitive tasks for you — without you having to click anything.

Think of it like having a personal assistant who:
- Sends you emails at specific times
- Watches a folder and reacts when new files appear
- Keeps a diary (log) of everything it does
- Sends you alerts when something goes wrong

---

## Real-World Example

Imagine you work at a company. Every day:
- At 9 AM, you need to send a status report email
- Every 10 minutes, check if new files came in from a client
- If a file arrives, process it and send a notification

Normally you would do this manually. This engine does it **automatically**.

---

## Folder Structure — What Each File Does

```
novotech/
│
├── main.py                    ← The START button. Run this to start the engine.
├── .env                       ← Stores your email and password (private settings)
├── requirements.txt           ← List of libraries the project needs
│
├── config/
│   ├── tasks_config.json      ← YOUR TASK LIST. Change this to control what runs.
│   └── config_loader.py       ← Reads the task list file
│
├── cli/
│   └── commands.py            ← Handles commands like: list, test-email, run
│
├── scheduler/
│   └── task_scheduler.py      ← The alarm clock — runs tasks on time
│
├── tasks/
│   ├── email_task.py          ← Sends an email (used when task type = "email")
│   ├── file_processor.py      ← Scans a folder and processes files
│   └── log_report.py          ← Reads the log file and emails a summary
│
├── utils/
│   ├── logger.py              ← Writes activity records to terminal and file
│   └── email_sender.py        ← Connects to Gmail and sends emails
│
├── monitor/
│   └── file_monitor.py        ← Watches a folder for new files in real time
│
├── logs/
│   └── automation.log         ← Record of everything that happened (auto-created)
│
└── watched_folder/            ← Drop files here to trigger file tasks
```

---

## How the Project Works — Step by Step

### Step 1 — You start the engine

You type in the terminal:
```
python main.py start
```

### Step 2 — It reads your task list

The engine opens `config/tasks_config.json` and reads all the tasks you have defined.
This file tells it:
- What to do (send email, process files, etc.)
- When to do it (every 10 minutes, at 9 AM, etc.)

### Step 3 — It starts two systems

**System 1: The Scheduler**
- Runs in the background
- Checks every second: "Is any task due right now?"
- If yes → runs that task
- Like an alarm clock that keeps checking the time

**System 2: The File Monitor**
- Watches the `watched_folder` folder
- If you drop a file there → immediately reacts
- Does NOT wait for a timer — happens instantly

### Step 4 — Tasks run automatically

When a task runs, the engine:
1. Logs "Task STARTED" to the terminal and log file
2. Runs the task (sends email, processes files, etc.)
3. Logs "Task COMPLETED" or "Task FAILED"
4. Sends you an email notification if configured

### Step 5 — You stop it with Ctrl+C

When you press `Ctrl+C`, the engine:
- Stops the scheduler
- Stops the file monitor
- Logs "Engine stopped"
- Exits cleanly

---

## The Config File — How to Control Tasks

The most important file for you is `config/tasks_config.json`.
**You never need to touch Python code** — just edit this file.

### How to change the timing

Open `config/tasks_config.json` in any text editor.

#### Change interval (every X minutes)

Find the task and change `"interval_minutes"`:

```json
{
  "name": "Heartbeat Email",
  "type": "email",
  "schedule": "interval",
  "interval_minutes": 10
}
```

- `"interval_minutes": 10` → runs every 10 minutes
- `"interval_minutes": 30` → runs every 30 minutes
- `"interval_minutes": 60` → runs every 1 hour
- `"interval_minutes": 1`  → runs every 1 minute

#### Change daily time

Find the task and change `"time"`:

```json
{
  "name": "Daily Morning Report",
  "type": "email",
  "schedule": "daily",
  "time": "09:00"
}
```

- `"time": "09:00"` → runs at 9:00 AM
- `"time": "14:30"` → runs at 2:30 PM
- `"time": "08:00"` → runs at 8:00 AM
- `"time": "23:59"` → runs at 11:59 PM

The time format is always `"HH:MM"` using 24-hour clock.

#### Disable a task (without deleting it)

```json
{
  "name": "Heartbeat Email",
  "enabled": false
}
```

Set `"enabled": false` to pause a task.
Set `"enabled": true` to turn it back on.

---

## Current Tasks in Your Config

| Task Name | What it does | When it runs |
|-----------|-------------|--------------|
| Heartbeat Email | Sends a simple status email | Every 10 minutes |
| Daily Morning Report | Sends a daily summary email | Every day at 9:00 AM |
| File Processor | Scans `watched_folder`, counts lines, saves report | Every 5 minutes |
| Log Report Generator | Emails the last 50 lines of the log file | Every 30 minutes |
| Folder Watcher | Watches `watched_folder` for new files | Instantly when file is added |

---

## Email System — How It Works

The email system uses **SMTP** (Simple Mail Transfer Protocol).
This is the same technology email apps like Outlook and Gmail use to send emails.

### Flow of an email being sent:

```
Your Python Code
      ↓
Connects to Gmail's SMTP server (smtp.gmail.com)
      ↓
Logs in with your email + app password
      ↓
Sends the email
      ↓
Gmail delivers it to the recipient
```

### Why App Password instead of real password?

Google does not allow programs to log in with your real password.
You need a special **App Password** that only works for this kind of program.

Your App Password is stored in the `.env` file:
```
EMAIL_PASSWORD=aryd wulg qjbw txgo
```

---

## The Log File — Your Activity Record

Every time something happens, it gets written to `logs/automation.log`.

Example log lines:
```
[2026-04-20 09:00:00] INFO     | --- Task STARTED: 'Daily Morning Report' ---
[2026-04-20 09:00:01] INFO     | Email sent successfully to: you@gmail.com
[2026-04-20 09:00:01] INFO     | --- Task COMPLETED: 'Daily Morning Report' | Duration: 1.2s ---
```

Each line has:
- `[timestamp]` — exact date and time
- `INFO / ERROR / WARNING` — how serious the message is
- The message itself

### View logs in the terminal:
```
python main.py logs          ← last 20 lines
python main.py logs -n 50   ← last 50 lines
```

---

## File Monitor — How It Reacts to New Files

The `watched_folder` folder is special. The engine watches it at all times.

When you drop a file in there:
1. The engine detects it immediately (within 1 second)
2. Logs "New file detected: yourfile.txt"
3. Sends you an email with the file name and size

Try it while the engine is running:
```
python main.py start
```
Then in another terminal, copy any file into `watched_folder/`.
Check your email — you'll get a notification.

---

## All Available Commands

| Command | What it does |
|---------|-------------|
| `python main.py start` | Start the engine (runs forever until Ctrl+C) |
| `python main.py start --no-monitor` | Start without file watching |
| `python main.py status` | Show recent log activity |
| `python main.py list` | Show all configured tasks |
| `python main.py test-email` | Send a test email (use this to verify setup) |
| `python main.py run "Task Name"` | Run one specific task right now |
| `python main.py logs` | Show last 20 log lines |
| `python main.py logs -n 100` | Show last 100 log lines |
| `python main.py --help` | Show help |

---

## Module Explanations

### `main.py`
The entry point. When you run `python main.py`, this file runs first.
It reads your command (start, list, etc.) and calls the right function.

### `config/tasks_config.json`
Your task list. Edit this file to change what the engine does.
It is a JSON file — a format that looks like `{ "key": "value" }`.

### `config/config_loader.py`
Reads and validates the task list file.
If a task has a missing field (like no name), this file catches the error.

### `scheduler/task_scheduler.py`
The scheduler runs in a background thread.
A thread is like a parallel worker — it runs at the same time as the main program.
Every 1 second it asks: "Is any task due?" and runs it if yes.

### `tasks/email_task.py`
When a task with `"type": "email"` is due, this file runs.
It takes the subject and body from the config and calls `email_sender.py`.

### `tasks/file_processor.py`
Scans the `watched_folder`, reads each file, counts lines, and writes a report.
The report is saved in `logs/file_report_TIMESTAMP.txt`.

### `tasks/log_report.py`
Opens the log file, counts errors/warnings, and sends a summary email.

### `utils/email_sender.py`
The core email function. It:
- Reads credentials from `.env`
- Connects to Gmail via SMTP
- Builds an HTML email
- Sends it

### `utils/logger.py`
Sets up the logging system. Every `logger.info(...)` or `logger.error(...)` call
in the project goes through this file and gets written to both the terminal and `logs/automation.log`.

### `monitor/file_monitor.py`
Uses the `watchdog` library to watch a folder.
When a file is created or modified, the `on_created()` or `on_modified()` function runs immediately.
Falls back to polling every 5 seconds if watchdog is not available.

### `cli/commands.py`
Defines all terminal commands using Python's `argparse` library.
When you type `python main.py list`, this file handles it and prints the task list.

---

## Common Questions

**Q: Why does my email go to spam?**
A: Gmail sometimes marks automated emails as spam. Check your spam folder and mark it as "Not spam".

**Q: Can I add more tasks?**
A: Yes. Just add another entry in `config/tasks_config.json` following the same format.

**Q: What if I make a mistake in tasks_config.json?**
A: The engine will show an error message and skip that task. Other tasks will still run.

**Q: How do I stop the engine?**
A: Press `Ctrl+C` in the terminal where it is running.

**Q: The engine stopped — will my scheduled tasks still run?**
A: No. The engine must be running for tasks to execute. You can use a tool like `nohup` or a system service to keep it running in the background.

**Q: Where are the generated file reports saved?**
A: In the `logs/` folder. Files named `file_report_YYYYMMDD_HHMMSS.txt`.

---

## How to Change Task Timing — Quick Reference

Open `config/tasks_config.json` and find the task you want to change.

For **interval** tasks — change `interval_minutes`:
- Every 1 minute:  `"interval_minutes": 1`
- Every 5 minutes:  `"interval_minutes": 5`
- Every 1 hour:     `"interval_minutes": 60`
- Every 2 hours:    `"interval_minutes": 120`

For **daily** tasks — change `time`:
- 8 AM:   `"time": "08:00"`
- 12 PM:  `"time": "12:00"`
- 6 PM:   `"time": "18:00"`
- 11 PM:  `"time": "23:00"`

After changing the file, **restart the engine** with `python main.py start`.

---

*This project was built as part of the Python Core Engineering course at Novotech.*
