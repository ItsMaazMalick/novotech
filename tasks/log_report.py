import os
from datetime import datetime
from utils.logger import logger
from utils.email_sender import send_email, send_task_failure_email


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
        subject = f"Log Report: {datetime.now().strftime('%Y-%m-%d %H:%M')}"

        log_html = "".join([
            f"<span style='color:{'red' if 'ERROR' in line else 'orange' if 'WARNING' in line else '#333'}'>"
            f"{line.strip()}</span><br>"
            for line in recent_lines
        ])

        body = f"""
        <h3>Log File Summary</h3>
        <table style="border-collapse: collapse; width: 100%;">
            <tr style="background: #f4f4f4;">
                <td style="padding: 8px; border: 1px solid #ddd;"><strong>Total log lines</strong></td>
                <td style="padding: 8px; border: 1px solid #ddd;">{total_lines}</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;">INFO messages</td>
                <td style="padding: 8px; border: 1px solid #ddd; color: green;">{info_count}</td>
            </tr>
            <tr style="background: #f4f4f4;">
                <td style="padding: 8px; border: 1px solid #ddd;">WARNING messages</td>
                <td style="padding: 8px; border: 1px solid #ddd; color: orange;">{warning_count}</td>
            </tr>
            <tr>
                <td style="padding: 8px; border: 1px solid #ddd;">ERROR messages</td>
                <td style="padding: 8px; border: 1px solid #ddd; color: red;">{error_count}</td>
            </tr>
        </table>
        <br>
        <h3>Last {len(recent_lines)} Log Lines:</h3>
        <div style="background: #1e1e1e; color: #d4d4d4; padding: 15px;
                    border-radius: 4px; font-family: monospace; font-size: 12px;">
            {log_html}
        </div>
        """

        success = send_email(subject=subject, body=body)

        if success:
            logger.info(f"Log report email sent. Lines: {total_lines}, Errors: {error_count}")
        else:
            logger.error(f"Failed to send log report email for task: '{task_name}'")
            return False

    return True
