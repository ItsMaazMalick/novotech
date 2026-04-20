import os
import sys
import time
import signal
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))

_scheduler = None
_monitor   = None


def print_banner() -> None:
    print("""
╔══════════════════════════════════════════════════════╗
║                                                      ║
║     DEVOPS-STYLE AUTOMATION ENGINE                   ║
║     Python Core Engineering Project                  ║
║                                                      ║
║     Commands:  python main.py --help                 ║
╚══════════════════════════════════════════════════════╝
    """)


def handle_shutdown(signum, frame) -> None:
    print("\n\n  Shutting down automation engine...")

    global _scheduler, _monitor

    if _scheduler and _scheduler.is_running():
        _scheduler.stop()
        print("  Scheduler stopped")

    if _monitor and _monitor.is_running():
        _monitor.stop()
        print("  File monitor stopped")

    from utils.logger import logger
    logger.info("Automation engine stopped by user.")

    print("  Goodbye!\n")
    sys.exit(0)


def cmd_start(args) -> None:
    global _scheduler, _monitor

    from utils.logger import logger
    from config.config_loader import load_config, get_active_tasks
    from scheduler.task_scheduler import TaskScheduler
    from monitor.file_monitor import FileMonitor

    print_banner()
    logger.info("=" * 60)
    logger.info("Automation Engine STARTING")
    logger.info(f"Start time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info(f"Config file: {args.config}")
    logger.info("=" * 60)

    config = load_config(args.config)
    tasks  = get_active_tasks(config)

    if not tasks:
        print("\n  No active tasks found. Check your config file.")
        print("  Run: python main.py init  to create a sample config\n")
        logger.warning("No active tasks found. Engine stopped.")
        return

    print(f"\n  Loaded {len(tasks)} active task(s) from config.")

    _scheduler = TaskScheduler()
    _scheduler.setup(tasks)
    _scheduler.start()

    if not args.no_monitor:
        _monitor = FileMonitor()
        _monitor.start(tasks)
    else:
        logger.info("File monitoring disabled (--no-monitor flag).")

    signal.signal(signal.SIGINT,  handle_shutdown)
    signal.signal(signal.SIGTERM, handle_shutdown)

    print("\n  Automation engine is running!")
    print("  Press Ctrl+C to stop.\n")
    print(f"  {'Task Name':<30} {'Type':<15} {'Schedule'}")
    print("  " + "-"*65)

    for task in tasks:
        name  = task.get("name", "?")[:29]
        ttype = task.get("type", "?")[:14]
        sched = task.get("schedule", "?")
        if sched == "interval":
            sched = f"every {task.get('interval_minutes', '?')} min"
        elif sched == "daily":
            sched = f"daily at {task.get('time', '?')}"
        print(f"  {name:<30} {ttype:<15} {sched}")

    print()
    logger.info("Automation engine is running. Waiting for scheduled tasks...")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        handle_shutdown(None, None)


def cmd_status(args) -> None:
    global _scheduler

    print("\n" + "="*55)
    print("  AUTOMATION ENGINE STATUS")
    print("="*55)

    log_file = os.path.join(os.path.dirname(__file__), "logs", "automation.log")

    if not os.path.exists(log_file):
        print("\n  Engine has not been started yet.")
        print("  Run: python main.py start\n")
        return

    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()

    recent = lines[-10:] if len(lines) > 10 else lines

    print(f"\n  Log file: {log_file}")
    print(f"  Total entries: {len(lines)}")
    print(f"\n  Recent activity:\n")

    for line in recent:
        print(f"    {line.rstrip()}")

    print()

    if _scheduler:
        tasks = _scheduler.get_active_tasks()
        if tasks:
            print("  Active tasks:")
            for t in tasks:
                print(f"    - {t['name']}: {t['status']} (ran {t['run_count']} times)")
    else:
        print("  (Start the engine to see live task status)\n")

    print("="*55 + "\n")


def cmd_init(args) -> None:
    config_path = os.path.join(os.path.dirname(__file__), "config", "tasks_config.json")

    if os.path.exists(config_path):
        print(f"\n  Config file already exists at: {config_path}")
        print("  To reset it, delete the file and run init again.\n")
    else:
        print(f"\n  Config file created at: {config_path}")
        print("  Edit it to configure your tasks.\n")


def main() -> None:
    from cli.commands import (
        create_parser,
        handle_list_command,
        handle_test_email_command,
        handle_run_command,
        handle_logs_command,
    )

    parser = create_parser()
    args   = parser.parse_args()

    if not args.command:
        parser.print_help()
        print("\n  Quick start:")
        print("  1. Edit the .env file with your email")
        print("  2. Run: python main.py test-email")
        print("  3. Run: python main.py start\n")
        sys.exit(0)

    if args.command == "start":
        cmd_start(args)
    elif args.command == "status":
        cmd_status(args)
    elif args.command == "list":
        handle_list_command(args.config)
    elif args.command == "test-email":
        handle_test_email_command(getattr(args, "to", None))
    elif args.command == "run":
        handle_run_command(args.task_name, args.config)
    elif args.command == "logs":
        handle_logs_command(args.lines)
    elif args.command == "init":
        cmd_init(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
