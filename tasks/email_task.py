from utils.logger import logger
from utils.email_sender import send_scheduled_email, send_task_failure_email


def run_email_task(task: dict) -> bool:
    task_name         = task.get("name", "Email Task")
    subject           = task.get("subject", f"Notification: {task_name}")
    body              = task.get("body", "This is an automated notification from the Automation Engine.")
    notify_on_failure = task.get("notify_on_failure", True)

    logger.info(f"Running email task: '{task_name}'")

    success = send_scheduled_email(task_name=task_name, subject=subject, body=body)

    if success:
        logger.info(f"Email task '{task_name}' completed successfully.")
        return True
    else:
        logger.error(f"Email task '{task_name}' failed to send email.")
        if notify_on_failure:
            send_task_failure_email(
                task_name=task_name,
                error_message="The email task could not send the email. Check your .env file configuration."
            )
        return False
