import os
import time
import threading
from datetime import datetime
from utils.logger import logger
from utils.email_sender import send_file_event_email, send_task_failure_email

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False
    logger.warning("watchdog library not installed. File monitoring will use polling mode.")

DEBOUNCE_SECONDS = 3


if WATCHDOG_AVAILABLE:
    class AutomationEventHandler(FileSystemEventHandler):

        def __init__(self, task: dict, notify: bool = True):
            super().__init__()
            self.task        = task
            self.notify      = notify
            self.task_name   = task.get("name", "File Watcher")
            self._last_event = {}
            self._lock       = threading.Lock()

        def _is_duplicate(self, file_path: str, event_type: str) -> bool:
            key = f"{file_path}:{event_type}"
            now = time.time()
            with self._lock:
                last = self._last_event.get(key, 0)
                if now - last < DEBOUNCE_SECONDS:
                    return True
                self._last_event[key] = now
            return False

        def on_created(self, event):
            if event.is_directory:
                return
            filename = os.path.basename(event.src_path)
            if self._is_duplicate(event.src_path, "created"):
                return
            logger.info(f"[FILE MONITOR] New file detected: {filename}")
            self._handle_file_event("created", event.src_path, filename)

        def on_modified(self, event):
            if event.is_directory:
                return
            filename = os.path.basename(event.src_path)
            if self._is_duplicate(event.src_path, "modified"):
                return
            logger.info(f"[FILE MONITOR] File modified: {filename}")
            self._handle_file_event("modified", event.src_path, filename)

        def on_deleted(self, event):
            if event.is_directory:
                return
            filename = os.path.basename(event.src_path)
            if self._is_duplicate(event.src_path, "deleted"):
                return
            logger.info(f"[FILE MONITOR] File deleted: {filename}")
            self._handle_file_event("deleted", event.src_path, filename)

        def _handle_file_event(self, event_type: str, file_path: str, filename: str):
            try:
                if event_type != "deleted" and os.path.exists(file_path):
                    file_size  = os.path.getsize(file_path)
                    file_ext   = os.path.splitext(filename)[1] or "unknown"
                    line_count = _count_lines(file_path)
                else:
                    file_size  = 0
                    file_ext   = os.path.splitext(filename)[1] or "unknown"
                    line_count = 0

                if self.notify:
                    send_file_event_email(
                        task_name=self.task_name,
                        event_type=event_type,
                        filename=filename,
                        file_path=file_path,
                        file_size=file_size,
                        file_ext=file_ext,
                        line_count=line_count,
                        watch_directory=self.task.get("watch_directory", "watched_folder"),
                    )

                logger.info(
                    f"[FILE MONITOR] Event: {event_type} | File: {filename} | Size: {file_size} bytes"
                )

            except Exception as e:
                error_msg = f"Error handling file event for '{filename}': {e}"
                logger.error(error_msg)
                if self.notify:
                    send_task_failure_email(self.task_name, error_msg)


def _count_lines(file_path: str) -> int:
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return len(f.readlines())
    except Exception:
        return 0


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
            logger.info(f"[FILE MONITOR] Watching: {watch_path} (task: '{task.get('name')}')")
        except Exception as e:
            logger.error(f"Failed to start file monitor for '{watch_path}': {e}")

    def _start_polling(self, task: dict, watch_path: str, notify: bool) -> None:
        task_name = task.get("name", "File Watcher")

        def poll_directory():
            known_files = set(os.listdir(watch_path)) if os.path.exists(watch_path) else set()
            known_mtimes = {}
            logger.info(f"[FILE MONITOR POLL] Watching: {watch_path}")

            while self.running:
                time.sleep(5)
                try:
                    current_files = set(os.listdir(watch_path))
                    new_files     = current_files - known_files

                    for filename in new_files:
                        file_path = os.path.join(watch_path, filename)
                        file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
                        line_count = _count_lines(file_path)
                        file_ext = os.path.splitext(filename)[1] or "unknown"
                        logger.info(f"[FILE MONITOR POLL] New file: {filename}")
                        if notify:
                            send_file_event_email(
                                task_name=task_name,
                                event_type="created",
                                filename=filename,
                                file_path=file_path,
                                file_size=file_size,
                                file_ext=file_ext,
                                line_count=line_count,
                                watch_directory=task.get("watch_directory", "watched_folder"),
                            )
                        known_mtimes[filename] = os.path.getmtime(file_path) if os.path.exists(file_path) else 0

                    for filename in current_files - new_files:
                        file_path = os.path.join(watch_path, filename)
                        if not os.path.exists(file_path):
                            continue
                        mtime = os.path.getmtime(file_path)
                        if filename in known_mtimes and mtime != known_mtimes[filename]:
                            file_size  = os.path.getsize(file_path)
                            line_count = _count_lines(file_path)
                            file_ext   = os.path.splitext(filename)[1] or "unknown"
                            logger.info(f"[FILE MONITOR POLL] File modified: {filename}")
                            if notify:
                                send_file_event_email(
                                    task_name=task_name,
                                    event_type="modified",
                                    filename=filename,
                                    file_path=file_path,
                                    file_size=file_size,
                                    file_ext=file_ext,
                                    line_count=line_count,
                                    watch_directory=task.get("watch_directory", "watched_folder"),
                                )
                            known_mtimes[filename] = mtime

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
