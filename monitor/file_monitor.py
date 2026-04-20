import os
import time
import threading
from datetime import datetime
from utils.logger import logger
from utils.email_sender import send_task_success_email, send_task_failure_email


try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    logger.warning("watchdog library not installed. File monitoring will use polling mode.")


if WATCHDOG_AVAILABLE:
    class AutomationEventHandler(FileSystemEventHandler):

        def __init__(self, task: dict, notify: bool = True):
            super().__init__()
            self.task      = task
            self.notify    = notify
            self.task_name = task.get("name", "File Watcher")

        def on_created(self, event):
            if event.is_directory:
                return
            filename = os.path.basename(event.src_path)
            logger.info(f"[FILE MONITOR] New file detected: {filename}")
            self._handle_file_event("created", event.src_path, filename)

        def on_modified(self, event):
            if event.is_directory:
                return
            filename = os.path.basename(event.src_path)
            logger.info(f"[FILE MONITOR] File modified: {filename}")
            self._handle_file_event("modified", event.src_path, filename)

        def _handle_file_event(self, event_type: str, file_path: str, filename: str):
            try:
                file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                details = (
                    f"A file was <strong>{event_type}</strong> in the watched folder.<br><br>"
                    f"<strong>File Name:</strong> {filename}<br>"
                    f"<strong>File Size:</strong> {file_size} bytes<br>"
                    f"<strong>Event Time:</strong> {timestamp}<br>"
                    f"<strong>Full Path:</strong> <code>{file_path}</code>"
                )

                if self.notify:
                    send_task_success_email(task_name=self.task_name, details=details)

                logger.info(
                    f"[FILE MONITOR] Processed event: {event_type} | "
                    f"File: {filename} | Size: {file_size} bytes"
                )

            except Exception as e:
                error_msg = f"Error handling file event for '{filename}': {e}"
                logger.error(error_msg)
                if self.notify:
                    send_task_failure_email(self.task_name, error_msg)


class FileMonitor:

    def __init__(self):
        self.observers     = []
        self.running       = False
        self._poll_threads = []

    def start(self, tasks: list) -> None:
        watch_tasks = [t for t in tasks if t.get("schedule") == "file_watch"]

        if not watch_tasks:
            logger.info("No file_watch tasks configured. File monitor not started.")
            return

        self.running = True
        project_root = os.path.dirname(os.path.dirname(__file__))

        for task in watch_tasks:
            watch_dir  = task.get("watch_directory", "watched_folder")
            watch_path = os.path.join(project_root, watch_dir)
            notify     = task.get("notify_on_complete", True)

            os.makedirs(watch_path, exist_ok=True)

            if WATCHDOG_AVAILABLE:
                self._start_watchdog(task, watch_path, notify)
            else:
                self._start_polling(task, watch_path, notify)

    def _start_watchdog(self, task: dict, watch_path: str, notify: bool) -> None:
        try:
            event_handler = AutomationEventHandler(task=task, notify=notify)
            observer = Observer()
            observer.schedule(event_handler, watch_path, recursive=False)
            observer.start()
            self.observers.append(observer)
            logger.info(f"[FILE MONITOR] Watching folder: {watch_path} (task: '{task.get('name')}')")
        except Exception as e:
            logger.error(f"Failed to start file monitor for '{watch_path}': {e}")

    def _start_polling(self, task: dict, watch_path: str, notify: bool) -> None:
        task_name = task.get("name", "File Watcher")

        def poll_directory():
            known_files = set(os.listdir(watch_path)) if os.path.exists(watch_path) else set()
            logger.info(f"[FILE MONITOR POLL] Watching: {watch_path}")

            while self.running:
                time.sleep(5)
                try:
                    current_files = set(os.listdir(watch_path))
                    new_files     = current_files - known_files

                    for filename in new_files:
                        file_path = os.path.join(watch_path, filename)
                        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                        logger.info(f"[FILE MONITOR POLL] New file: {filename}")
                        if notify:
                            send_task_success_email(
                                task_name=task_name,
                                details=f"New file detected: {filename} ({file_size} bytes)"
                            )
                    known_files = current_files

                except Exception as e:
                    logger.error(f"Error in polling monitor: {e}")

        thread = threading.Thread(target=poll_directory, daemon=True, name=f"poll-{task_name}")
        thread.start()
        self._poll_threads.append(thread)

    def stop(self) -> None:
        self.running = False
        for observer in self.observers:
            try:
                observer.stop()
                observer.join(timeout=2)
            except Exception:
                pass
        self.observers.clear()
        logger.info("[FILE MONITOR] All file monitors stopped.")

    def is_running(self) -> bool:
        return self.running and len(self.observers) > 0
