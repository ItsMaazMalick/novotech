import json
import os
from utils.logger import logger


def load_config(config_path: str = None) -> dict:
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "config",
            "tasks_config.json"
        )

    if not os.path.exists(config_path):
        logger.warning(
            f"Config file not found at: {config_path}\n"
            "  Run: python main.py init  to create a sample config file."
        )
        return {"tasks": []}

    try:
        with open(config_path, "r", encoding="utf-8") as file:
            if config_path.endswith(".json"):
                config = json.load(file)
                logger.info(f"Configuration loaded from: {config_path}")
                return config

            elif config_path.endswith((".yaml", ".yml")):
                try:
                    import yaml
                    config = yaml.safe_load(file)
                    logger.info(f"Configuration loaded from: {config_path}")
                    return config
                except ImportError:
                    logger.error("PyYAML is not installed. Run: pip install pyyaml")
                    return {"tasks": []}
            else:
                logger.error(f"Unsupported config format: {config_path}. Use .json or .yaml")
                return {"tasks": []}

    except json.JSONDecodeError as e:
        logger.error(f"Config file has invalid JSON format! Error: {e}")
        return {"tasks": []}

    except Exception as e:
        logger.error(f"Unexpected error reading config file: {e}")
        return {"tasks": []}


def validate_task(task: dict) -> tuple[bool, str]:
    required_fields = ["name", "type", "schedule"]

    for field in required_fields:
        if field not in task:
            return False, f"Missing required field: '{field}'"

    valid_types = ["email", "file_processor", "log_report", "file_watch"]
    if task["type"] not in valid_types:
        return False, f"Unknown task type: '{task['type']}'. Valid: {', '.join(valid_types)}"

    valid_schedules = ["interval", "daily", "file_watch", "once"]
    if task["schedule"] not in valid_schedules:
        return False, f"Unknown schedule: '{task['schedule']}'. Valid: {', '.join(valid_schedules)}"

    if task["schedule"] == "interval" and "interval_minutes" not in task:
        return False, "Tasks with 'interval' schedule must have 'interval_minutes' field."

    if task["schedule"] == "daily" and "time" not in task:
        return False, "Tasks with 'daily' schedule must have 'time' field (e.g., '09:00')."

    return True, ""


def get_active_tasks(config: dict) -> list:
    tasks = config.get("tasks", [])
    active = []

    for task in tasks:
        if task.get("enabled", True):
            is_valid, error = validate_task(task)
            if is_valid:
                active.append(task)
            else:
                logger.warning(f"Skipping invalid task '{task.get('name', 'UNKNOWN')}': {error}")

    logger.info(f"Found {len(active)} active task(s) in config.")
    return active
