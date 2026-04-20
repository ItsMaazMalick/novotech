import smtplib
import os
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


def send_email(subject: str, body: str, receiver: str = None) -> bool:
    config = load_email_config()

    if not config["sender"] or config["sender"] == "your_email@gmail.com":
        logger.error(
            "EMAIL NOT CONFIGURED: Please edit the .env file and set your "
            "EMAIL_SENDER and EMAIL_PASSWORD."
        )
        return False

    if not config["password"] or config["password"] == "your_app_password_here":
        logger.error(
            "EMAIL PASSWORD MISSING: Please set EMAIL_PASSWORD in your .env file. "
            "For Gmail, generate an App Password at myaccount.google.com/apppasswords"
        )
        return False

    to_address = receiver or config["receiver"]
    if not to_address:
        logger.error("No recipient email address found. Set EMAIL_RECEIVER in .env file.")
        return False

    try:
        message = MIMEMultipart("alternative")
        message["Subject"] = f"[AutoEngine] {subject}"
        message["From"]    = config["sender"]
        message["To"]      = to_address

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        html_body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; padding: 20px; color: #333;">
            <div style="max-width: 600px; margin: auto; border: 1px solid #ddd;
                        border-radius: 8px; padding: 20px;">
                <h2 style="color: #2c3e50;">Automation Engine Notification</h2>
                <hr style="border: 1px solid #eee;">
                <h3 style="color: #2980b9;">{subject}</h3>
                <p style="font-size: 15px; line-height: 1.6;">{body}</p>
                <hr style="border: 1px solid #eee;">
                <p style="color: #999; font-size: 12px;">
                    Sent at: {timestamp}<br>
                    Automation Engine — DevOps-Style Task Runner
                </p>
            </div>
        </body>
        </html>
        """

        plain_body = f"{subject}\n\n{body}\n\nSent at: {timestamp}"

        message.attach(MIMEText(plain_body, "plain"))
        message.attach(MIMEText(html_body, "html"))

        logger.info(f"Connecting to SMTP server: {config['smtp_server']}:{config['smtp_port']}")

        with smtplib.SMTP(config["smtp_server"], config["smtp_port"]) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(config["sender"], config["password"])
            server.sendmail(config["sender"], to_address, message.as_string())

        logger.info(f"Email sent successfully to: {to_address} | Subject: {subject}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error(
            "EMAIL AUTHENTICATION FAILED!\n"
            "  - Make sure EMAIL_SENDER is correct in .env\n"
            "  - Make sure EMAIL_PASSWORD is a Gmail App Password (not your real password)\n"
            "  - Generate App Password at: myaccount.google.com/apppasswords"
        )
        return False

    except smtplib.SMTPConnectError:
        logger.error(
            "CANNOT CONNECT TO EMAIL SERVER!\n"
            "  - Check your internet connection\n"
            "  - Make sure SMTP_SERVER and SMTP_PORT are correct in .env"
        )
        return False

    except Exception as e:
        logger.error(f"Unexpected error while sending email: {e}")
        return False


def send_task_success_email(task_name: str, details: str = "") -> bool:
    subject = f"Task Completed: {task_name}"
    body = (
        f"The task <strong>'{task_name}'</strong> completed successfully.<br><br>"
        f"{details if details else 'No additional details.'}"
    )
    return send_email(subject, body)


def send_task_failure_email(task_name: str, error_message: str = "") -> bool:
    subject = f"Task FAILED: {task_name}"
    body = (
        f"The task <strong>'{task_name}'</strong> encountered an error and failed.<br><br>"
        f"<strong>Error Details:</strong><br>"
        f"<pre style='background:#fee; padding:10px; border-radius:4px;'>"
        f"{error_message if error_message else 'No error details available.'}"
        f"</pre><br>"
        f"Please check the log file at <code>logs/automation.log</code> for more information."
    )
    return send_email(subject, body)
