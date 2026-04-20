import argparse
import os
import sys


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description=(
            "DevOps-Style Automation Engine\n"
            "Python Core Engineering Project\n\n"
            "An automation engine that runs tasks on a schedule,\n"
            "monitors files, and sends email notifications."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python main.py start              Start the engine with default config\n"
            "  python main.py start -c my.json   Start with a custom config file\n"
            "  python main.py status             Show running tasks\n"
            "  python main.py list               List all tasks from config\n"
            "  python main.py test-email         Send a test email\n"
            "  python main.py run 'Daily Report' Run a specific task now\n"
            "  python main.py init               Create sample config file\n"
        )
    )

    subparsers = parser.add_subparsers(dest="command", title="Commands", metavar="<command>")

    start_parser = subparsers.add_parser("start", help="Start the automation engine")
    start_parser.add_argument(
        "-c", "--config",
        default="config/tasks_config.json",
        metavar="CONFIG_FILE",
        help="Path to config file (default: config/tasks_config.json)"
    )
    start_parser.add_argument(
        "--no-monitor",
        action="store_true",
        help="Disable file monitoring"
    )

    subparsers.add_parser("status", help="Show current status of the automation engine")

    list_parser = subparsers.add_parser("list", help="List all tasks from config file")
    list_parser.add_argument(
        "-c", "--config",
        default="config/tasks_config.json",
        metavar="CONFIG_FILE",
        help="Path to config file (default: config/tasks_config.json)"
    )

    email_parser = subparsers.add_parser("test-email", help="Send a test email to verify configuration")
    email_parser.add_argument("--to", metavar="EMAIL_ADDRESS", help="Override the recipient email")

    subparsers.add_parser("init", help="Create a sample configuration file")

    run_parser = subparsers.add_parser("run", help="Run a specific task immediately")
    run_parser.add_argument("task_name", metavar="TASK_NAME", help="Name of the task to run")
    run_parser.add_argument(
        "-c", "--config",
        default="config/tasks_config.json",
        metavar="CONFIG_FILE",
        help="Path to config file"
    )

    logs_parser = subparsers.add_parser("logs", help="View recent log entries")
    logs_parser.add_argument("-n", "--lines", type=int, default=20, metavar="N", help="Number of lines to show")

    return parser


def handle_list_command(config_path: str) -> None:
    from config.config_loader import load_config

    config = load_config(config_path)
    tasks  = config.get("tasks", [])

    if not tasks:
        print("\nNo tasks found in config file.")
        return

    print(f"\n{'='*60}")
    print(f"  CONFIGURED TASKS ({len(tasks)} total)")
    print(f"{'='*60}")

    for i, task in enumerate(tasks, 1):
        enabled = task.get("enabled", True)
        status  = "ACTIVE" if enabled else "DISABLED"
        sched   = task.get("schedule", "unknown")

        if sched == "interval":
            timing = f"every {task.get('interval_minutes', '?')} minute(s)"
        elif sched == "daily":
            timing = f"daily at {task.get('time', '?')}"
        elif sched == "file_watch":
            timing = f"when files change in '{task.get('watch_directory', '?')}'"
        else:
            timing = sched

        print(f"\n  [{i}] {task.get('name', 'Unnamed')}")
        print(f"      Type:     {task.get('type', 'unknown')}")
        print(f"      Schedule: {timing}")
        print(f"      Status:   {status}")

    print(f"\n{'='*60}\n")


def handle_test_email_command(to_address: str = None) -> None:
    from utils.email_sender import send_email

    print("\n" + "="*50)
    print("  TEST EMAIL")
    print("="*50)
    print("Sending a test email...\n")

    success = send_email(
        subject="Test Email - Automation Engine Working!",
        body=(
            "Congratulations!<br><br>"
            "Your email configuration is working correctly.<br>"
            "The Automation Engine can now send email notifications.<br><br>"
            "You're all set!"
        ),
        receiver=to_address
    )

    if success:
        print("Test email sent successfully!")
        print("Check your inbox (and spam folder just in case)\n")
    else:
        print("Test email FAILED!")
        print("  Please check:")
        print("  1. Your EMAIL_SENDER in .env file")
        print("  2. Your EMAIL_PASSWORD in .env file")
        print("     (Must be a Gmail App Password, not your real password)")
        print("  3. Internet connection\n")
        print("  How to get a Gmail App Password:")
        print("  Go to myaccount.google.com")
        print("  Security -> 2-Step Verification (must be ON)")
        print("  App Passwords -> Generate for 'Mail'\n")


def handle_run_command(task_name: str, config_path: str) -> None:
    from config.config_loader import load_config, get_active_tasks

    config = load_config(config_path)
    tasks  = get_active_tasks(config)

    target_task = None
    for task in tasks:
        if task.get("name", "").lower() == task_name.lower():
            target_task = task
            break

    if not target_task:
        print(f"\n  Error: No task named '{task_name}' found in config.")
        print(f"  Use 'python main.py list' to see available tasks.\n")
        sys.exit(1)

    print(f"\n  Running task: '{target_task['name']}' ({target_task['type']})")
    print("  " + "-"*40)

    from scheduler.task_scheduler import TaskScheduler
    scheduler = TaskScheduler()
    scheduler._execute_task(target_task)

    print("\n  Task execution complete. Check logs for details.\n")


def handle_logs_command(lines: int) -> None:
    log_file = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        "logs", "automation.log"
    )

    if not os.path.exists(log_file):
        print("\n  No log file found yet.")
        print("  The log file is created when the engine starts.\n")
        return

    print(f"\n{'='*60}")
    print(f"  LAST {lines} LOG LINES")
    print(f"  File: {log_file}")
    print(f"{'='*60}\n")

    with open(log_file, "r", encoding="utf-8") as f:
        all_lines = f.readlines()

    recent = all_lines[-lines:] if len(all_lines) > lines else all_lines

    for line in recent:
        print(" ", line.rstrip())

    print(f"\n{'='*60}")
    print(f"  Total log entries: {len(all_lines)}")
    print(f"{'='*60}\n")
