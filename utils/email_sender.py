import smtplib
import os
import socket
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from utils.logger import logger


def load_email_config() -> dict:
    try:
        from dotenv import load_dotenv
        env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
        load_dotenv(env_path)
    except ImportError:
        logger.warning("python-dotenv not installed. Reading environment variables directly.")

    return {
        "sender":      os.getenv("EMAIL_SENDER", ""),
        "password":    os.getenv("EMAIL_PASSWORD", ""),
        "receiver":    os.getenv("EMAIL_RECEIVER", ""),
        "smtp_server": os.getenv("SMTP_SERVER", "smtp.gmail.com"),
        "smtp_port":   int(os.getenv("SMTP_PORT", "587")),
    }


def _get_hostname() -> str:
    try:
        return socket.gethostname()
    except Exception:
        return "unknown-host"


def _base_template(header_color: str, status_label: str, status_color: str,
                   title: str, content: str) -> str:
    timestamp = datetime.now().strftime("%A, %B %d %Y at %H:%M:%S")
    hostname  = _get_hostname()

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
</head>
<body style="margin:0; padding:0; background-color:#f0f2f5; font-family: 'Segoe UI', Arial, sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#f0f2f5; padding: 30px 0;">
    <tr>
      <td align="center">
        <table width="620" cellpadding="0" cellspacing="0"
               style="background:#ffffff; border-radius:8px; overflow:hidden;
                      box-shadow: 0 2px 8px rgba(0,0,0,0.08);">

          <!-- HEADER BAND -->
          <tr>
            <td style="background:{header_color}; padding: 22px 32px;">
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td>
                    <span style="color:#ffffff; font-size:18px; font-weight:700;
                                 letter-spacing:0.5px;">Automation Engine</span>
                    <br>
                    <span style="color:rgba(255,255,255,0.75); font-size:12px;">
                      DevOps-Style Task Runner
                    </span>
                  </td>
                  <td align="right">
                    <span style="background:{status_color}; color:#fff; font-size:11px;
                                 font-weight:700; padding:4px 12px; border-radius:20px;
                                 letter-spacing:0.8px; text-transform:uppercase;">
                      {status_label}
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- TITLE ROW -->
          <tr>
            <td style="padding: 28px 32px 8px 32px;">
              <p style="margin:0; font-size:20px; font-weight:700; color:#1a1a2e;">
                {title}
              </p>
            </td>
          </tr>

          <!-- CONTENT -->
          <tr>
            <td style="padding: 12px 32px 24px 32px; font-size:14px;
                       line-height:1.7; color:#444;">
              {content}
            </td>
          </tr>

          <!-- DIVIDER -->
          <tr>
            <td style="padding: 0 32px;">
              <hr style="border:none; border-top:1px solid #eaeaea; margin:0;">
            </td>
          </tr>

          <!-- FOOTER -->
          <tr>
            <td style="padding: 18px 32px; background:#fafafa; border-radius:0 0 8px 8px;">
              <table width="100%" cellpadding="0" cellspacing="0">
                <tr>
                  <td style="font-size:11px; color:#999; line-height:1.6;">
                    <strong style="color:#666;">Sent:</strong> {timestamp}<br>
                    <strong style="color:#666;">Host:</strong> {hostname}<br>
                    <strong style="color:#666;">System:</strong> Python Automation Engine v1.0
                  </td>
                  <td align="right" style="font-size:11px; color:#bbb;">
                    This is an automated message.<br>Do not reply to this email.
                  </td>
                </tr>
              </table>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def _info_row(label: str, value: str) -> str:
    return f"""
    <tr>
      <td style="padding:8px 12px; font-size:13px; color:#555; width:38%;
                 background:#f8f9fa; border-bottom:1px solid #eee;">
        <strong>{label}</strong>
      </td>
      <td style="padding:8px 12px; font-size:13px; color:#333;
                 border-bottom:1px solid #eee; word-break:break-all;">
        {value}
      </td>
    </tr>"""


def send_email(subject: str, body: str, receiver: str = None) -> bool:
    config = load_email_config()

    if not config["sender"] or config["sender"] == "your_email@gmail.com":
        logger.error("EMAIL NOT CONFIGURED: Please edit the .env file and set EMAIL_SENDER and EMAIL_PASSWORD.")
        return False

    if not config["password"] or config["password"] == "your_app_password_here":
        logger.error("EMAIL PASSWORD MISSING: Set EMAIL_PASSWORD in .env (use a Gmail App Password).")
        return False

    to_address = receiver or config["receiver"]
    if not to_address:
        logger.error("No recipient email address. Set EMAIL_RECEIVER in .env file.")
        return False

    try:
        message = MIMEMultipart("alternative")
        message["Subject"] = f"[AutoEngine] {subject}"
        message["From"]    = f"Automation Engine <{config['sender']}>"
        message["To"]      = to_address

        plain_body = f"{subject}\n\n{body}\n\nSent at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        message.attach(MIMEText(plain_body, "plain"))
        message.attach(MIMEText(body if "<html" in body else _wrap_plain_body(subject, body), "html"))

        with smtplib.SMTP(config["smtp_server"], config["smtp_port"]) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(config["sender"], config["password"])
            server.sendmail(config["sender"], to_address, message.as_string())

        logger.info(f"Email sent to: {to_address} | Subject: {subject}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error("EMAIL AUTH FAILED: Check EMAIL_SENDER and EMAIL_PASSWORD in .env")
        return False
    except smtplib.SMTPConnectError:
        logger.error("SMTP CONNECT FAILED: Check internet connection and SMTP settings in .env")
        return False
    except Exception as e:
        logger.error(f"Unexpected email error: {e}")
        return False


def _wrap_plain_body(subject: str, body: str) -> str:
    content = f"<p>{body}</p>"
    return _base_template("#2c3e50", "NOTIFICATION", "#3498db", subject, content)


def send_task_success_email(task_name: str, details: str = "") -> bool:
    subject = f"Task Completed: {task_name}"

    content = f"""
    <p style="color:#27ae60; font-weight:600; font-size:15px; margin:0 0 16px 0;">
      Task executed successfully with no errors.
    </p>

    <table width="100%" cellpadding="0" cellspacing="0"
           style="border:1px solid #e0e0e0; border-radius:6px; overflow:hidden; margin-bottom:20px;">
      {_info_row("Task Name", task_name)}
      {_info_row("Status", '<span style="color:#27ae60; font-weight:700;">COMPLETED</span>')}
      {_info_row("Completed At", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))}
    </table>

    {"<div style='background:#f0faf0; border-left:4px solid #27ae60; padding:14px 16px; border-radius:4px; margin-top:8px; font-size:13px; color:#2d5a27;'>" + details + "</div>" if details else ""}
    """

    html = _base_template("#27ae60", "SUCCESS", "#2ecc71", subject, content)
    return send_email(subject, html)


def send_task_failure_email(task_name: str, error_message: str = "") -> bool:
    subject = f"Task Failed: {task_name}"

    content = f"""
    <p style="color:#c0392b; font-weight:600; font-size:15px; margin:0 0 16px 0;">
      A task encountered an error and could not complete successfully.
    </p>

    <table width="100%" cellpadding="0" cellspacing="0"
           style="border:1px solid #e0e0e0; border-radius:6px; overflow:hidden; margin-bottom:20px;">
      {_info_row("Task Name", task_name)}
      {_info_row("Status", '<span style="color:#c0392b; font-weight:700;">FAILED</span>')}
      {_info_row("Failed At", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))}
    </table>

    <p style="margin:16px 0 8px 0; font-size:13px; font-weight:700; color:#555;">Error Details:</p>
    <div style="background:#fff5f5; border:1px solid #fcc; border-left:4px solid #e74c3c;
                padding:14px 16px; border-radius:4px; font-family:monospace; font-size:12px;
                color:#922; white-space:pre-wrap; word-break:break-all;">
{error_message if error_message else "No error details available."}
    </div>

    <p style="margin-top:20px; font-size:13px; color:#777;">
      Check <code style="background:#f4f4f4; padding:2px 6px; border-radius:3px;">
      logs/automation.log</code> for the full error trace.
    </p>
    """

    html = _base_template("#c0392b", "FAILED", "#e74c3c", subject, content)
    return send_email(subject, html)


def send_file_event_email(task_name: str, event_type: str, filename: str,
                           file_path: str, file_size: int, file_ext: str,
                           line_count: int, watch_directory: str) -> bool:

    event_labels = {
        "created":  ("File Detected",  "#2980b9", "#3498db", "NEW FILE"),
        "modified": ("File Modified",  "#d35400", "#e67e22", "MODIFIED"),
        "deleted":  ("File Deleted",   "#7f8c8d", "#95a5a6", "DELETED"),
    }

    label, header_color, badge_color, badge_text = event_labels.get(
        event_type, ("File Event", "#2c3e50", "#7f8c8d", "EVENT")
    )

    subject = f"{label}: {filename}"

    size_display = (
        f"{file_size / 1024:.1f} KB" if file_size >= 1024
        else f"{file_size} bytes"
    )

    content = f"""
    <p style="font-size:14px; color:#444; margin:0 0 20px 0;">
      A file has been <strong>{event_type}</strong> in the monitored directory.
      The details are listed below.
    </p>

    <table width="100%" cellpadding="0" cellspacing="0"
           style="border:1px solid #e0e0e0; border-radius:6px; overflow:hidden; margin-bottom:20px;">
      {_info_row("File Name", f'<strong>{filename}</strong>')}
      {_info_row("Event Type", f'<span style="font-weight:700; text-transform:uppercase; color:{header_color};">{event_type}</span>')}
      {_info_row("File Extension", file_ext if file_ext else "No extension")}
      {_info_row("File Size", size_display)}
      {_info_row("Line Count", str(line_count) if event_type != "deleted" else "N/A")}
      {_info_row("Watched Folder", watch_directory)}
      {_info_row("Full Path", f'<code style="font-size:12px; background:#f4f4f4; padding:2px 4px; border-radius:3px;">{file_path}</code>')}
      {_info_row("Event Time", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))}
      {_info_row("Triggered By Task", task_name)}
    </table>
    """

    html = _base_template(header_color, badge_text, badge_color, subject, content)
    return send_email(subject, html)


def send_scheduled_email(task_name: str, subject: str, body: str) -> bool:
    full_subject = subject

    content = f"""
    <p style="font-size:14px; color:#444; margin:0 0 20px 0;">
      This is a scheduled notification from the Automation Engine.
    </p>

    <table width="100%" cellpadding="0" cellspacing="0"
           style="border:1px solid #e0e0e0; border-radius:6px; overflow:hidden; margin-bottom:20px;">
      {_info_row("Task Name", task_name)}
      {_info_row("Sent At", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))}
      {_info_row("Schedule Type", "Automated")}
    </table>

    <div style="background:#f8f9fa; border-left:4px solid #3498db; padding:16px 18px;
                border-radius:4px; font-size:14px; color:#333; line-height:1.7;">
      {body}
    </div>
    """

    html = _base_template("#2c3e50", "SCHEDULED", "#3498db", full_subject, content)
    return send_email(full_subject, html)


def send_log_report_email(task_name: str, total_lines: int, info_count: int,
                           warning_count: int, error_count: int,
                           recent_lines: list) -> bool:
    subject = f"Log Report — {datetime.now().strftime('%Y-%m-%d %H:%M')}"

    health_color = "#27ae60" if error_count == 0 else "#e74c3c" if error_count > 5 else "#e67e22"
    health_label = "HEALTHY" if error_count == 0 else "CRITICAL" if error_count > 5 else "WARNING"

    log_rows = ""
    for line in recent_lines:
        line = line.strip()
        if "ERROR" in line:
            row_color = "#fff5f5"
            text_color = "#c0392b"
        elif "WARNING" in line:
            row_color = "#fffbf0"
            text_color = "#d35400"
        else:
            row_color = "#ffffff"
            text_color = "#555"
        log_rows += (
            f'<tr style="background:{row_color};">'
            f'<td style="padding:4px 10px; font-size:11px; font-family:monospace; '
            f'color:{text_color}; border-bottom:1px solid #f0f0f0;">{line}</td></tr>'
        )

    content = f"""
    <p style="font-size:14px; color:#444; margin:0 0 20px 0;">
      Periodic log analysis report. System health status:
      <strong style="color:{health_color};">{health_label}</strong>
    </p>

    <table width="100%" cellpadding="0" cellspacing="0"
           style="border:1px solid #e0e0e0; border-radius:6px; overflow:hidden; margin-bottom:24px;">
      {_info_row("Total Log Entries", str(total_lines))}
      {_info_row("INFO Messages", f'<span style="color:#2980b9; font-weight:700;">{info_count}</span>')}
      {_info_row("WARNING Messages", f'<span style="color:#e67e22; font-weight:700;">{warning_count}</span>')}
      {_info_row("ERROR Messages", f'<span style="color:#c0392b; font-weight:700;">{error_count}</span>')}
      {_info_row("Report Generated", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))}
    </table>

    <p style="margin:0 0 8px 0; font-size:13px; font-weight:700; color:#555;">
      Recent Log Entries (last {len(recent_lines)}):
    </p>
    <div style="border:1px solid #e0e0e0; border-radius:6px; overflow:hidden; max-height:400px; overflow-y:auto;">
      <table width="100%" cellpadding="0" cellspacing="0">
        {log_rows if log_rows else '<tr><td style="padding:12px; color:#999; font-size:13px;">No log entries found.</td></tr>'}
      </table>
    </div>
    """

    html = _base_template("#2c3e50", health_label, health_color, subject, content)
    return send_email(subject, html)
