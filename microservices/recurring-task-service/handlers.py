"""
Recurring Task Service Event Handlers

Handles task.completed events and creates next occurrence for recurring tasks.
"""

import logging
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


async def create_next_occurrence(
    original_task_id: str,
    task_title: str,
    recurrence_json: Dict[str, Any]
) -> Optional[str]:
    """
    Create the next occurrence of a recurring task

    Args:
        original_task_id: ID of the completed task
        task_title: Title of the task
        recurrence_json: Recurrence rule (frequency, interval)

    Returns:
        str: ID of the newly created task, or None if failed
    """
    try:
        frequency = recurrence_json.get("frequency")
        interval = recurrence_json.get("interval", 1)

        logger.info(
            f"Creating next occurrence for recurring task",
            extra={
                "original_task_id": original_task_id,
                "frequency": frequency,
                "interval": interval
            }
        )

        # Calculate next due date based on recurrence rule
        next_due_date = calculate_next_due_date(frequency, interval)

        # TODO: Call backend API to create the next task
        # For now, just log the action
        logger.info(
            f"Would create next occurrence: '{task_title}' due at {next_due_date.isoformat()}",
            extra={
                "original_task_id": original_task_id,
                "next_due_date": next_due_date.isoformat()
            }
        )

        # In a real implementation:
        # 1. Call backend API via Dapr Service Invocation
        # 2. Create new task with same title, description, priority, tags
        # 3. Set new due_date based on recurrence rule
        # 4. Copy recurrence_rule to new task
        # 5. Return new task ID

        # Placeholder: return a mock task ID
        return f"next-{original_task_id}"

    except Exception as e:
        logger.error(f"Failed to create next occurrence: {str(e)}")
        return None


def calculate_next_due_date(frequency: str, interval: int) -> datetime:
    """
    Calculate the next due date based on recurrence rule

    Args:
        frequency: Recurrence frequency (daily, weekly, monthly, custom)
        interval: Interval for recurrence

    Returns:
        datetime: Next due date
    """
    now = datetime.utcnow()

    if frequency == "daily":
        return now + timedelta(days=interval)
    elif frequency == "weekly":
        return now + timedelta(weeks=interval)
    elif frequency == "monthly":
        # Approximate: 30 days per month
        return now + timedelta(days=30 * interval)
    elif frequency == "custom":
        # For custom, use interval as days
        return now + timedelta(days=interval)
    else:
        # Default to daily
        return now + timedelta(days=interval)
