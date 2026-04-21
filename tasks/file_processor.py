import os
from datetime import datetime
from utils.logger import logger
from utils.email_sender import send_task_success_email, send_task_failure_email, send_scheduled_email


def run_file_processor_task(task: dict) -> bool:
    task_name       = task.get("name", "File Processor")
    watch_dir       = task.get("watch_directory", "watched_folder")
    output_dir      = task.get("output_directory", "logs")
    notify_complete = task.get("notify_on_complete", True)
    notify_failure  = task.get("notify_on_failure", True)

    logger.info(f"Running file processor task: '{task_name}'")

    project_root = os.path.dirname(os.path.dirname(__file__))
    watch_path   = os.path.join(project_root, watch_dir)
    output_path  = os.path.join(project_root, output_dir)

    os.makedirs(watch_path,  exist_ok=True)
    os.makedirs(output_path, exist_ok=True)

    try:
        all_items = os.listdir(watch_path)
        files = [f for f in all_items if os.path.isfile(os.path.join(watch_path, f))]

        if not files:
            logger.info(f"No files found in '{watch_dir}'. Nothing to process.")
            return True

        logger.info(f"Found {len(files)} file(s) in '{watch_dir}' to process.")

    except Exception as e:
        error_msg = f"Could not read directory '{watch_dir}': {e}"
        logger.error(error_msg)
        if notify_failure:
            send_task_failure_email(task_name, error_msg)
        return False

    processed_files = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    for filename in files:
        file_path = os.path.join(watch_path, filename)
        file_info = _process_single_file(file_path, filename)
        processed_files.append(file_info)
        logger.info(f"Processed: {filename} ({file_info['size_bytes']} bytes)")

    report_filename = f"file_report_{timestamp}.txt"
    report_path     = os.path.join(output_path, report_filename)

    try:
        _write_report(report_path, task_name, processed_files, watch_dir)
        logger.info(f"Report saved to: {report_path}")
    except Exception as e:
        logger.error(f"Could not write report: {e}")

    if notify_complete:
        file_rows = "".join([
            f"• {f['name']}  |  {f['size_bytes']} bytes  |  {f['line_count']} lines<br>"
            for f in processed_files
        ])
        details = (
            f"Scanned <strong>{watch_dir}</strong> and processed "
            f"<strong>{len(processed_files)}</strong> file(s).<br><br>"
            f"<strong>Files Processed:</strong><br>{file_rows}<br>"
            f"Report saved to: <code>{report_filename}</code>"
        )
        send_task_success_email(task_name, details)

    return True


def _process_single_file(file_path: str, filename: str) -> dict:
    info = {
        "name":         filename,
        "path":         file_path,
        "size_bytes":   os.path.getsize(file_path),
        "line_count":   0,
        "file_type":    os.path.splitext(filename)[1] or "unknown",
        "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "error":        None,
    }

    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            info["line_count"] = len(f.readlines())
    except Exception as e:
        info["error"] = str(e)

    return info


def _write_report(report_path: str, task_name: str, files: list, source_dir: str) -> None:
    with open(report_path, "w", encoding="utf-8") as report:
        report.write("=" * 60 + "\n")
        report.write(f"FILE PROCESSING REPORT\n")
        report.write(f"Task: {task_name}\n")
        report.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        report.write(f"Source Directory: {source_dir}\n")
        report.write("=" * 60 + "\n\n")
        report.write(f"Total Files Processed: {len(files)}\n\n")

        for i, file_info in enumerate(files, 1):
            report.write(f"File #{i}: {file_info['name']}\n")
            report.write(f"  Type:       {file_info['file_type']}\n")
            report.write(f"  Size:       {file_info['size_bytes']} bytes\n")
            report.write(f"  Lines:      {file_info['line_count']}\n")
            report.write(f"  Processed:  {file_info['processed_at']}\n")
            if file_info["error"]:
                report.write(f"  Error:      {file_info['error']}\n")
            report.write("\n")

        report.write("=" * 60 + "\n")
        report.write("END OF REPORT\n")
