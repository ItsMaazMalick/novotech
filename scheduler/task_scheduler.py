import time
import threading
import schedule
from datetime import datetime
from utils.logger import logger


class TaskScheduler:

    def __init__(self):
        self._thread    = None
        self._running   = False
        self._task_list = []
        self._lock      = threading.Lock()

    def setup(self, tasks: list) -> None:
        schedule.clear()
        self._task_list = []

        schedulable_tasks = [
            t for t in tasks
            if t.get("schedule") in ("interval", "daily", "once")
        ]

        if not schedulable_tasks:
            logger.info("No scheduled tasks found in config.")
            return

        for task in schedulable_tasks:
            self._register_task(task)

        logger.info(f"Scheduler setup complete. {len(self._task_list)} task(s) registered.")

    def _register_task(self, task: dict) -> None:
        task_name     = task.get("name", "Unnamed Task")
        schedule_type = task.get("schedule")

        def task_runner():
            self._execute_task(task)

        try:
            if schedule_type == "interval":
                interval = task.get("interval_minutes", 10)
                schedule.every(interval).minutes.do(task_runner)
                logger.info(f"Registered task '{task_name}': every {interval} minute(s)")

            elif schedule_type == "daily":
                run_time = task.get("time", "09:00")
                schedule.every().day.at(run_time).do(task_runner)
                logger.info(f"Registered task '{task_name}': daily at {run_time}")

            elif schedule_type == "once":
                schedule.every(1).seconds.do(task_runner).tag("once", task_name)
                logger.info(f"Registered task '{task_name}': run once")

            with self._lock:
                self._task_list.append({
                    "name":      task_name,
                    "type":      task.get("type"),
                    "schedule":  schedule_type,
                    "last_run":  None,
                    "run_count": 0,
                    "status":    "pending",
                })

        except Exception as e:
            logger.error(f"Failed to register task '{task_name}': {e}")

    def _execute_task(self, task: dict) -> None:
        task_name  = task.get("name", "Unnamed Task")
        task_type  = task.get("type")
        start_time = datetime.now()

        logger.info(f"--- Task STARTED: '{task_name}' ({task_type}) at {start_time.strftime('%H:%M:%S')} ---")
        self._update_task_status(task_name, "running", start_time)

        try:
            success = False

            if task_type == "email":
                from tasks.email_task import run_email_task
                success = run_email_task(task)

            elif task_type == "file_processor":
                from tasks.file_processor import run_file_processor_task
                success = run_file_processor_task(task)

            elif task_type == "log_report":
                from tasks.log_report import run_log_report_task
                success = run_log_report_task(task)

            else:
                logger.warning(f"Unknown task type: '{task_type}' for task '{task_name}'")

            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            status   = "completed" if success else "failed"

            if success:
                logger.info(f"--- Task COMPLETED: '{task_name}' | Duration: {duration:.1f}s ---")
            else:
                logger.error(f"--- Task FAILED: '{task_name}' | Duration: {duration:.1f}s ---")

            self._update_task_status(task_name, status, start_time)

            if task.get("schedule") == "once":
                schedule.clear(task_name)

        except Exception as e:
            logger.error(f"--- Task CRASHED: '{task_name}' | Unexpected error: {e} ---")
            self._update_task_status(task_name, "crashed", start_time)

            if task.get("notify_on_failure", True):
                try:
                    from utils.email_sender import send_task_failure_email
                    send_task_failure_email(
                        task_name=task_name,
                        error_message=f"Task crashed with unexpected error: {e}"
                    )
                except Exception:
                    pass

    def _update_task_status(self, task_name: str, status: str, run_time: datetime) -> None:
        with self._lock:
            for t in self._task_list:
                if t["name"] == task_name:
                    t["status"]   = status
                    t["last_run"] = run_time.strftime("%Y-%m-%d %H:%M:%S")
                    if status in ("completed", "failed", "crashed"):
                        t["run_count"] = t.get("run_count", 0) + 1
                    break

    def start(self) -> None:
        if self._running:
            logger.warning("Scheduler is already running.")
            return

        self._running = True
        self._thread  = threading.Thread(
            target=self._run_loop,
            daemon=True,
            name="TaskScheduler"
        )
        self._thread.start()
        logger.info("Scheduler started. Running in background thread.")

    def _run_loop(self) -> None:
        while self._running:
            try:
                schedule.run_pending()
            except Exception as e:
                logger.error(f"Scheduler loop error: {e}")
            time.sleep(1)

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)
        schedule.clear()
        logger.info("Scheduler stopped.")

    def get_active_tasks(self) -> list:
        with self._lock:
            return list(self._task_list)

    def get_next_run_times(self) -> list:
        return [
            {"next_run": str(job.next_run), "interval": str(job.interval), "unit": str(job.unit)}
            for job in schedule.get_jobs()
        ]

    def is_running(self) -> bool:
        return self._running
