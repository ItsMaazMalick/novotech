import os
from datetime import datetime
from utils.logger import logger
from utils.email_sender import send_log_report_email, send_task_failure_email


def run_log_report_task(task: dict) -> bool:
    task_name       = task.get("name", "Log Report")
    log_file        = task.get("log_file", "logs/automation.log")
    report_lines    = task.get("report_lines", 50)
    notify_complete = task.get("notify_on_complete", True)
    notify_failure  = task.get("notify_on_failure", True)

    logger.info(f"Running log report task: '{task_name}'")

    project_root  = os.path.dirname(os.path.dirname(__file__))
    log_file_path = os.path.join(project_root, log_file)

    if not os.path.exists(log_file_path):
        error_msg = f"Log file not found: {log_file_path}"
        logger.warning(error_msg)
        if notify_failure:
            send_task_failure_email(task_name, error_msg)
        return False

    try:
        with open(log_file_path, "r", encoding="utf-8") as f:
            all_lines = f.readlines()
    except Exception as e:
        error_msg = f"Could not read log file: {e}"
        logger.error(error_msg)
        if notify_failure:
            send_task_failure_email(task_name, error_msg)
        return False

    total_lines   = len(all_lines)
    error_count   = sum(1 for line in all_lines if "ERROR" in line)
    warning_count = sum(1 for line in all_lines if "WARNING" in line)
    info_count    = sum(1 for line in all_lines if "INFO" in line)
    recent_lines  = all_lines[-report_lines:] if total_lines > report_lines else all_lines

    if notify_complete:
        success = send_log_report_email(
            task_name=task_name,
            total_lines=total_lines,
            info_count=info_count,
            warning_count=warning_count,
            error_count=error_count,
            recent_lines=recent_lines,
        )

        if success:
            logger.info(f"Log report sent. Total: {total_lines}, Errors: {error_count}, Warnings: {warning_count}")
        else:
            logger.error(f"Failed to send log report email for task: '{task_name}'")
            return False

    return True
