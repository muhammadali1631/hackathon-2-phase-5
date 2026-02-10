from typing import Dict, Any, List, Optional
from sqlmodel import Session, select
from ..models.task import Task, TaskCreate, TaskUpdate
from ..models.user import User, UserProfileResponse
import json
from datetime import datetime
import asyncio
from ..dapr.pubsub import publish_to_kafka
from ..dapr.jobs import schedule_reminder
from ..models.events import (
    create_task_created_event,
    create_task_updated_event,
    create_task_completed_event,
    create_task_deleted_event
)

class ToolsService:
    def __init__(self):
        pass

    def get_available_tools(self) -> List[Dict[str, Any]]:
        """
        Return the list of available tools in Cohere-compatible format
        """
        tools = [
            {
                "name": "add_task",
                "description": "Add a new task for the user with optional priority, tags, due date, reminder, and recurrence. Examples: 'Add urgent task meeting with tags work and client due tomorrow at 3pm', 'Add recurring task water plants every 3 days', 'Create weekly team standup every Monday at 10am'",
                "parameter_definitions": {
                    "title": {
                        "description": "The title of the task",
                        "type": "str",
                        "required": True
                    },
                    "description": {
                        "description": "The description of the task",
                        "type": "str",
                        "required": False
                    },
                    "user_id": {
                        "description": "The user ID for whom to create the task",
                        "type": "int",
                        "required": True
                    },
                    "priority": {
                        "description": "Task priority: low, medium, high, or urgent",
                        "type": "str",
                        "required": False
                    },
                    "tags": {
                        "description": "Array of tags for categorization (e.g., ['work', 'meeting'])",
                        "type": "list",
                        "required": False
                    },
                    "due_date": {
                        "description": "Due date and time in ISO 8601 format (e.g., '2024-12-25T15:00:00Z')",
                        "type": "str",
                        "required": False
                    },
                    "remind_at": {
                        "description": "Reminder date and time in ISO 8601 format, must be before due_date",
                        "type": "str",
                        "required": False
                    },
                    "recurrence_rule": {
                        "description": "Recurrence configuration as dict with 'frequency' (daily/weekly/monthly/custom) and 'interval' (number). Requires due_date.",
                        "type": "dict",
                        "required": False
                    }
                }
            },
            {
                "name": "list_tasks",
                "description": "List tasks for the user with optional filters",
                "parameter_definitions": {
                    "user_id": {
                        "description": "The user ID whose tasks to list",
                        "type": "int",
                        "required": True
                    },
                    "status": {
                        "description": "Filter by task status ('all', 'pending', 'completed')",
                        "type": "str",
                        "required": False,
                        "default": "all"
                    }
                }
            },
            {
                "name": "complete_task",
                "description": "Mark a task as completed",
                "parameter_definitions": {
                    "task_id": {
                        "description": "The ID of the task to complete",
                        "type": "int",
                        "required": True
                    },
                    "user_id": {
                        "description": "The user ID who owns the task",
                        "type": "int",
                        "required": True
                    }
                }
            },
            {
                "name": "delete_task",
                "description": "Delete a task",
                "parameter_definitions": {
                    "task_id": {
                        "description": "The ID of the task to delete",
                        "type": "int",
                        "required": True
                    },
                    "user_id": {
                        "description": "The user ID who owns the task",
                        "type": "int",
                        "required": True
                    }
                }
            },
            {
                "name": "update_task",
                "description": "Update a task's information including priority, tags, due date, reminder, and recurrence. Examples: 'Update task 5 priority to urgent', 'Add tags work and client to task 3', 'Set task 2 due date to tomorrow at 2pm', 'Make task 4 repeat weekly'",
                "parameter_definitions": {
                    "task_id": {
                        "description": "The ID of the task to update",
                        "type": "int",
                        "required": True
                    },
                    "title": {
                        "description": "The new title for the task",
                        "type": "str",
                        "required": False
                    },
                    "description": {
                        "description": "The new description for the task",
                        "type": "str",
                        "required": False
                    },
                    "completed": {
                        "description": "Whether the task is completed",
                        "type": "bool",
                        "required": False
                    },
                    "priority": {
                        "description": "Task priority: low, medium, high, or urgent",
                        "type": "str",
                        "required": False
                    },
                    "tags": {
                        "description": "Array of tags for categorization",
                        "type": "list",
                        "required": False
                    },
                    "due_date": {
                        "description": "Due date and time in ISO 8601 format (e.g., '2024-12-25T15:00:00Z')",
                        "type": "str",
                        "required": False
                    },
                    "remind_at": {
                        "description": "Reminder date and time in ISO 8601 format, must be before due_date",
                        "type": "str",
                        "required": False
                    },
                    "recurrence_rule": {
                        "description": "Recurrence configuration as dict with 'frequency' (daily/weekly/monthly/custom) and 'interval' (number). Requires due_date.",
                        "type": "dict",
                        "required": False
                    },
                    "user_id": {
                        "description": "The user ID who owns the task",
                        "type": "int",
                        "required": True
                    }
                }
            },
            {
                "name": "get_user_profile",
                "description": "Get the user's profile information",
                "parameter_definitions": {
                    "user_id": {
                        "description": "The ID of the user to get profile for",
                        "type": "int",
                        "required": True
                    }
                }
            }
        ]
        return tools

    def execute_tool(self, session: Session, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool with given arguments
        """
        try:
            if tool_name == "add_task":
                return self._add_task(session, arguments)
            elif tool_name == "list_tasks":
                return self._list_tasks(session, arguments)
            elif tool_name == "complete_task":
                return self._complete_task(session, arguments)
            elif tool_name == "delete_task":
                return self._delete_task(session, arguments)
            elif tool_name == "update_task":
                return self._update_task(session, arguments)
            elif tool_name == "get_user_profile":
                return self._get_user_profile(session, arguments)
            else:
                return {"error": f"Unknown tool: {tool_name}", "success": False}
        except Exception as e:
            return {"error": str(e), "success": False}

    def _add_task(self, session: Session, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add a new task for the user with Phase V support (priority, tags, due_date, remind_at, recurrence_rule)
        """
        user_id = args.get("user_id")

        # Ensure user_id is an integer for the database query
        user_id_int = int(user_id) if isinstance(user_id, str) else user_id

        title = args.get("title")
        description = args.get("description", "")
        # Phase V: Extract priority, tags, due_date, remind_at, and recurrence_rule
        priority = args.get("priority")
        tags = args.get("tags", [])
        due_date = args.get("due_date")
        remind_at = args.get("remind_at")
        recurrence_rule = args.get("recurrence_rule")

        # Verify user exists
        user_statement = select(User).where(User.id == user_id_int)
        user = session.exec(user_statement).first()
        if not user:
            return {"error": "User not found", "success": False}

        # Create task with Phase V fields
        from ..models.task import TaskStatus, TaskPriority, RecurrenceFrequency
        from datetime import datetime

        # Validate priority if provided
        task_priority = None
        if priority:
            try:
                task_priority = TaskPriority(priority.lower())
            except ValueError:
                return {"error": f"Invalid priority: {priority}. Must be low, medium, high, or urgent", "success": False}

        # Parse dates if provided
        due_date_obj = None
        remind_at_obj = None

        if due_date:
            try:
                due_date_obj = datetime.fromisoformat(due_date.replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                return {"error": f"Invalid due_date format. Use ISO 8601 format (e.g., '2024-12-25T15:00:00Z')", "success": False}

        if remind_at:
            try:
                remind_at_obj = datetime.fromisoformat(remind_at.replace('Z', '+00:00'))
            except (ValueError, AttributeError):
                return {"error": f"Invalid remind_at format. Use ISO 8601 format", "success": False}

            # Validate remind_at is before due_date
            if not due_date_obj:
                return {"error": "A due_date is required when setting a reminder", "success": False}

            if remind_at_obj >= due_date_obj:
                return {"error": "Reminder time must be before the due date", "success": False}

        # Phase V: Validate and process recurrence_rule
        recurrence_rule_obj = None
        if recurrence_rule:
            if not due_date_obj:
                return {"error": "A due_date is required for recurring tasks", "success": False}

            # Validate recurrence_rule structure
            if not isinstance(recurrence_rule, dict):
                return {"error": "recurrence_rule must be a dictionary with 'frequency' and 'interval'", "success": False}

            frequency = recurrence_rule.get('frequency')
            interval = recurrence_rule.get('interval', 1)

            # Validate frequency
            valid_frequencies = ['daily', 'weekly', 'monthly', 'custom']
            if frequency not in valid_frequencies:
                return {"error": f"Invalid frequency: {frequency}. Must be one of {valid_frequencies}", "success": False}

            # Validate interval
            try:
                interval = int(interval)
                if interval < 1 or interval > 365:
                    return {"error": "Recurrence interval must be between 1 and 365", "success": False}
            except (ValueError, TypeError):
                return {"error": "Recurrence interval must be a valid integer", "success": False}

            recurrence_rule_obj = {
                'frequency': frequency,
                'interval': interval
            }

        task = Task(
            title=title,
            description=description,
            completed=False,
            status=TaskStatus.TODO,
            user_id=user_id_int,
            priority=task_priority,
            tags=tags if tags else None,
            due_date=due_date_obj,
            remind_at=remind_at_obj,
            recurrence_rule=recurrence_rule_obj
        )

        session.add(task)
        session.commit()
        session.refresh(task)

        # Publish task.created event
        try:
            event_data = create_task_created_event(
                task_id=str(task.id),
                title=task.title,
                description=task.description,
                priority=task.priority.value if task.priority else "medium",
                tags=task.tags or [],
                user_id=str(user_id_int),
                due_date=task.due_date.isoformat() if task.due_date else None,
                remind_at=task.remind_at.isoformat() if task.remind_at else None,
                recurrence_json=task.recurrence_rule
            )
            asyncio.run(publish_to_kafka("task-events", event_data))
        except Exception as e:
            # Log error but don't fail the operation
            print(f"Warning: Failed to publish task.created event: {e}")

        # Schedule reminder via Dapr Jobs API if remind_at is set
        if task.remind_at:
            try:
                success = asyncio.run(schedule_reminder(
                    task_id=str(task.id),
                    user_id=str(user_id_int),
                    remind_at=task.remind_at.isoformat()
                ))
                if success:
                    print(f"Reminder scheduled for task {task.id} at {task.remind_at.isoformat()}")
                else:
                    print(f"Warning: Failed to schedule reminder for task {task.id}")
            except Exception as e:
                print(f"Warning: Failed to schedule reminder via Dapr Jobs API: {e}")

        # Build response message with all Phase V info
        message = f"Task '{task.title}' has been added successfully!"
        if task_priority:
            message += f" Priority: {task_priority.value}"
        if tags:
            message += f" Tags: {', '.join(tags)}"
        if due_date_obj:
            message += f" Due: {due_date_obj.strftime('%B %d, %Y at %I:%M %p')}"
        if remind_at_obj:
            message += f" Reminder: {remind_at_obj.strftime('%B %d, %Y at %I:%M %p')}"
        if recurrence_rule_obj:
            freq = recurrence_rule_obj['frequency']
            interval = recurrence_rule_obj['interval']
            message += f" Repeats: Every {interval} {freq if interval == 1 else freq + 's'}"

        return {
            "success": True,
            "task_id": task.id,
            "message": message
        }

    def _list_tasks(self, session: Session, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        List tasks for the user with optional filters
        """
        user_id = args.get("user_id")
        print(f"DEBUG: _list_tasks called with user_id: {user_id} (type: {type(user_id)})")

        # Let's also check what tasks exist in the database for debugging
        all_users_stmt = select(Task.user_id).distinct()
        all_user_ids = session.exec(all_users_stmt).all()
        print(f"DEBUG: All user IDs in tasks table: {all_user_ids}")

        # Count tasks for this specific user
        user_task_count = session.exec(select(Task).where(Task.user_id == user_id)).all()
        print(f"DEBUG: Found {len(user_task_count)} tasks for user_id {user_id}")

        for task in user_task_count:
            print(f"DEBUG: Task {task.id} for user {task.user_id}: {task.title}")

        status_filter = args.get("status", "all")  # all, pending, completed

        # Ensure user_id is an integer for the database query
        user_id_int = int(user_id) if isinstance(user_id, str) else user_id
        print(f"DEBUG: Using user_id_int: {user_id_int} (original: {user_id})")

        # Build query
        statement = select(Task).where(Task.user_id == user_id_int)

        if status_filter == "pending":
            statement = statement.where(Task.completed == False)
        elif status_filter == "completed":
            statement = statement.where(Task.completed == True)

        statement = statement.order_by(Task.created_at.desc())
        tasks = session.exec(statement).all()

        task_list = []
        for task in tasks:
            task_list.append({
                "id": task.id,
                "title": task.title,
                "description": task.description,
                "completed": task.completed,
                "created_at": task.created_at.isoformat()
            })

        print(f"DEBUG: Returning {len(task_list)} tasks for user {user_id}")
        return {
            "success": True,
            "tasks": task_list,
            "count": len(task_list),
            "message": f"Found {len(task_list)} tasks for user {user_id}" if len(task_list) > 0 else f"You don't have any tasks assigned to you at the moment."
        }

    def _complete_task(self, session: Session, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Mark a task as completed
        """
        task_id = args.get("task_id")
        user_id = args.get("user_id")

        # Ensure user_id is an integer for the database query
        user_id_int = int(user_id) if isinstance(user_id, str) else user_id

        # Get task and verify ownership
        statement = select(Task).where(Task.id == task_id, Task.user_id == user_id_int)
        task = session.exec(statement).first()

        if not task:
            return {"error": "Task not found or access denied", "success": False}

        # Update task
        task.completed = True
        session.add(task)
        session.commit()
        session.refresh(task)

        # Publish task.completed event
        try:
            event_data = create_task_completed_event(
                task_id=str(task.id),
                user_id=str(user_id_int),
                task_title=task.title,
                recurrence_json=task.recurrence_rule
            )
            asyncio.run(publish_to_kafka("task-events", event_data))
        except Exception as e:
            print(f"Warning: Failed to publish task.completed event: {e}")

        return {
            "success": True,
            "message": f"Task '{task.title}' has been marked as completed!"
        }

    def _delete_task(self, session: Session, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Delete a task
        """
        task_id = args.get("task_id")
        user_id = args.get("user_id")

        # Ensure user_id is an integer for the database query
        user_id_int = int(user_id) if isinstance(user_id, str) else user_id

        # Get task and verify ownership
        statement = select(Task).where(Task.id == task_id, Task.user_id == user_id_int)
        task = session.exec(statement).first()

        if not task:
            return {"error": "Task not found or access denied", "success": False}

        # Capture task snapshot before deletion
        task_snapshot = {
            "title": task.title,
            "description": task.description,
            "status": "completed" if task.completed else "pending",
            "priority": task.priority.value if task.priority else None,
            "tags": task.tags or [],
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "created_at": task.created_at.isoformat()
        }

        # Delete task
        session.delete(task)
        session.commit()

        # Publish task.deleted event
        try:
            event_data = create_task_deleted_event(
                task_id=str(task_id),
                user_id=str(user_id_int),
                task_snapshot=task_snapshot
            )
            asyncio.run(publish_to_kafka("task-events", event_data))
        except Exception as e:
            print(f"Warning: Failed to publish task.deleted event: {e}")

        return {
            "success": True,
            "message": f"Task '{task.title}' has been deleted!"
        }

    def _update_task(self, session: Session, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a task's information with Phase V support (priority, tags, due_date, remind_at, recurrence_rule)
        """
        task_id = args.get("task_id")
        user_id = args.get("user_id")

        # Ensure user_id is an integer for the database query
        user_id_int = int(user_id) if isinstance(user_id, str) else user_id

        # Get task and verify ownership
        statement = select(Task).where(Task.id == task_id, Task.user_id == user_id_int)
        task = session.exec(statement).first()

        if not task:
            return {"error": "Task not found or access denied", "success": False}

        # Capture previous values for audit
        previous_values = {}
        changes = {}

        # Update fields if provided
        if "title" in args and args["title"] is not None:
            previous_values["title"] = task.title
            changes["title"] = args["title"]
            task.title = args["title"]
        if "description" in args and args["description"] is not None:
            previous_values["description"] = task.description
            changes["description"] = args["description"]
            task.description = args["description"]
        if "completed" in args and args["completed"] is not None:
            previous_values["completed"] = task.completed
            changes["completed"] = args["completed"]
            task.completed = args["completed"]

        # Phase V: Update priority, tags, due_date, remind_at, and recurrence_rule
        if "priority" in args and args["priority"] is not None:
            from ..models.task import TaskPriority
            try:
                previous_values["priority"] = task.priority.value if task.priority else None
                changes["priority"] = args["priority"].lower()
                task.priority = TaskPriority(args["priority"].lower())
            except ValueError:
                return {"error": f"Invalid priority: {args['priority']}. Must be low, medium, high, or urgent", "success": False}

        if "tags" in args and args["tags"] is not None:
            previous_values["tags"] = task.tags
            changes["tags"] = args["tags"]
            task.tags = args["tags"]

        # Phase V: Handle due_date, remind_at, and recurrence_rule updates
        from datetime import datetime

        if "due_date" in args:
            if args["due_date"] is not None:
                try:
                    task.due_date = datetime.fromisoformat(args["due_date"].replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    return {"error": f"Invalid due_date format. Use ISO 8601 format", "success": False}
            else:
                task.due_date = None
                # If due_date is removed, also remove remind_at and recurrence_rule
                task.remind_at = None
                task.recurrence_rule = None

        if "remind_at" in args:
            if args["remind_at"] is not None:
                try:
                    remind_at_obj = datetime.fromisoformat(args["remind_at"].replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    return {"error": f"Invalid remind_at format. Use ISO 8601 format", "success": False}

                # Validate remind_at requires due_date
                if not task.due_date:
                    return {"error": "A due_date is required when setting a reminder", "success": False}

                # Validate remind_at is before due_date
                if remind_at_obj >= task.due_date:
                    return {"error": "Reminder time must be before the due date", "success": False}

                task.remind_at = remind_at_obj
            else:
                task.remind_at = None

        # Phase V: Handle recurrence_rule updates
        if "recurrence_rule" in args:
            if args["recurrence_rule"] is not None:
                recurrence_rule = args["recurrence_rule"]

                # Validate recurrence requires due_date
                if not task.due_date:
                    return {"error": "A due_date is required for recurring tasks", "success": False}

                # Validate recurrence_rule structure
                if not isinstance(recurrence_rule, dict):
                    return {"error": "recurrence_rule must be a dictionary with 'frequency' and 'interval'", "success": False}

                frequency = recurrence_rule.get('frequency')
                interval = recurrence_rule.get('interval', 1)

                # Validate frequency
                valid_frequencies = ['daily', 'weekly', 'monthly', 'custom']
                if frequency not in valid_frequencies:
                    return {"error": f"Invalid frequency: {frequency}. Must be one of {valid_frequencies}", "success": False}

                # Validate interval
                try:
                    interval = int(interval)
                    if interval < 1 or interval > 365:
                        return {"error": "Recurrence interval must be between 1 and 365", "success": False}
                except (ValueError, TypeError):
                    return {"error": "Recurrence interval must be a valid integer", "success": False}

                task.recurrence_rule = {
                    'frequency': frequency,
                    'interval': interval
                }
            else:
                task.recurrence_rule = None

        session.add(task)
        session.commit()
        session.refresh(task)

        # Publish task.updated event if there were changes
        if changes:
            try:
                event_data = create_task_updated_event(
                    task_id=str(task.id),
                    user_id=str(user_id_int),
                    changes=changes,
                    previous_values=previous_values
                )
                asyncio.run(publish_to_kafka("task-events", event_data))
            except Exception as e:
                print(f"Warning: Failed to publish task.updated event: {e}")

        return {
            "success": True,
            "message": f"Task '{task.title}' has been updated!"
        }

    def _get_user_profile(self, session: Session, args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get the user's profile information
        """
        user_id = args.get("user_id")

        # Get user
        statement = select(User).where(User.id == user_id)
        user = session.exec(statement).first()

        if not user:
            return {"error": "User not found", "success": False}

        # Format response
        profile_response = UserProfileResponse(
            id=str(user.id),
            email=user.email,
            name=user.name,
            createdAt=user.created_at.isoformat()
        )

        return {
            "success": True,
            "profile": profile_response.dict(),
            "message": "User profile retrieved successfully"
        }