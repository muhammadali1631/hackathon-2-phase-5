from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import Session, select, or_, and_, func
from typing import List, Optional
from src.models.task import Task, TaskStatus, TaskPriority
from src.schemas.task import TaskCreate, TaskUpdate, TaskResponse, TaskToggleComplete
from src.schemas.filters import TaskFilterParams
from db import get_session_dep
from auth import get_current_user_id
from datetime import datetime, timezone

router = APIRouter()

@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, current_user_id: int = Depends(get_current_user_id), session: Session = Depends(get_session_dep)):
    """Create a new task for the authenticated user with Phase V support (priority, tags)"""
    # Create task with user_id from authenticated user
    db_task = Task(
        title=task.title,
        description=task.description,
        completed=False,  # Default to not completed
        status=TaskStatus.TODO,  # Phase V: Default status
        user_id=current_user_id,
        # Phase V: New fields
        priority=task.priority,
        tags=task.tags,
        due_date=task.due_date,
        remind_at=task.remind_at,
        recurrence_rule=task.recurrence_rule
    )

    session.add(db_task)
    session.commit()
    session.refresh(db_task)

    # Return task using new TaskResponse schema
    now = datetime.now(timezone.utc)
    return TaskResponse.from_task(db_task, now)

@router.get("/", response_model=List[TaskResponse])
def get_tasks(
    current_user_id: int = Depends(get_current_user_id),
    session: Session = Depends(get_session_dep),
    # Phase V: Enhanced search and filtering parameters
    search: Optional[str] = Query(None, max_length=255, description="Search in title and description"),
    status: Optional[TaskStatus] = Query(None, description="Filter by task status"),
    priority: Optional[List[TaskPriority]] = Query(None, description="Filter by priority (multiple allowed)"),
    tags: Optional[List[str]] = Query(None, description="Filter by tags (multiple allowed)"),
    due_date_from: Optional[datetime] = Query(None, description="Filter tasks due after this date"),
    due_date_to: Optional[datetime] = Query(None, description="Filter tasks due before this date"),
    sort_by: str = Query("created_at", pattern="^(due_date|priority|created_at|title)$", description="Sort field"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    # Backward compatibility: legacy parameters
    status_filter: Optional[str] = Query(None, description="Legacy status filter (all, pending, completed)"),
    sort: Optional[str] = Query(None, description="Legacy sort parameter (created, title)")
):
    """Get all tasks for the authenticated user with comprehensive search, filtering, and sorting (Phase V)"""
    # Build base query for current user
    statement = select(Task).where(Task.user_id == current_user_id)

    # Phase V: Full-text search on title and description
    if search:
        search_pattern = f"%{search}%"
        statement = statement.where(
            or_(
                Task.title.ilike(search_pattern),
                Task.description.ilike(search_pattern)
            )
        )

    # Phase V: Status filtering
    if status:
        statement = statement.where(Task.status == status)
    elif status_filter:  # Backward compatibility
        if status_filter == "pending":
            statement = statement.where(Task.completed == False)
        elif status_filter == "completed":
            statement = statement.where(Task.completed == True)

    # Phase V: Priority filtering (multiple priorities)
    if priority:
        statement = statement.where(Task.priority.in_(priority))

    # Phase V: Tag filtering (tasks must have ALL specified tags)
    if tags:
        for tag in tags:
            # PostgreSQL JSONB contains operator
            statement = statement.where(func.jsonb_exists(Task.tags, tag))

    # Phase V: Due date range filtering
    if due_date_from:
        statement = statement.where(Task.due_date >= due_date_from)
    if due_date_to:
        statement = statement.where(Task.due_date <= due_date_to)

    # Phase V: Sorting
    sort_field = sort_by
    sort_direction = sort_order

    # Backward compatibility for legacy sort parameter
    if sort:
        if sort == "title":
            sort_field = "title"
            sort_direction = "asc"
        elif sort == "created":
            sort_field = "created_at"
            sort_direction = "desc"

    # Apply sorting
    if sort_field == "due_date":
        order_column = Task.due_date
    elif sort_field == "priority":
        # Priority order: urgent > high > medium > low > null
        # Use CASE statement for custom priority ordering
        order_column = func.coalesce(
            func.case(
                (Task.priority == TaskPriority.URGENT, 4),
                (Task.priority == TaskPriority.HIGH, 3),
                (Task.priority == TaskPriority.MEDIUM, 2),
                (Task.priority == TaskPriority.LOW, 1),
                else_=0
            ),
            0
        )
    elif sort_field == "title":
        order_column = Task.title
    else:  # created_at
        order_column = Task.created_at

    if sort_direction == "asc":
        statement = statement.order_by(order_column.asc())
    else:
        statement = statement.order_by(order_column.desc())

    # Phase V: Pagination
    statement = statement.offset(offset).limit(limit)

    # Execute query
    db_tasks = session.exec(statement).all()

    # Convert to response format with Phase V fields
    now = datetime.now(timezone.utc)
    return [TaskResponse.from_task(db_task, now) for db_task in db_tasks]

@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, current_user_id: int = Depends(get_current_user_id), session: Session = Depends(get_session_dep)):
    """Get a specific task by ID for the authenticated user"""
    db_task = session.get(Task, task_id)

    # Check if task exists and belongs to current user
    if not db_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if db_task.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to access this task"
        )

    # Return task with Phase V fields
    now = datetime.now(timezone.utc)
    return TaskResponse.from_task(db_task, now)

@router.put("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, current_user_id: int = Depends(get_current_user_id), session: Session = Depends(get_session_dep)):
    """Update a specific task by ID for the authenticated user with Phase V support"""
    db_task = session.get(Task, task_id)

    # Check if task exists and belongs to current user
    if not db_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if db_task.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task"
        )

    # Update fields if provided
    update_data = task_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_task, field, value)

    # Update the timestamp
    db_task.updated_at = datetime.now(timezone.utc)

    session.add(db_task)
    session.commit()
    session.refresh(db_task)

    # Return task with Phase V fields
    now = datetime.now(timezone.utc)
    return TaskResponse.from_task(db_task, now)

@router.patch("/{task_id}/complete", response_model=TaskResponse)
def toggle_task_completion(task_id: int, task_toggle: TaskToggleComplete, current_user_id: int = Depends(get_current_user_id), session: Session = Depends(get_session_dep)):
    """Toggle the completion status of a specific task for the authenticated user"""
    db_task = session.get(Task, task_id)

    # Check if task exists and belongs to current user
    if not db_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if db_task.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this task"
        )

    # Toggle completion status
    db_task.completed = task_toggle.completed
    db_task.status = TaskStatus.COMPLETED if task_toggle.completed else TaskStatus.TODO
    db_task.updated_at = datetime.now(timezone.utc)

    session.add(db_task)
    session.commit()
    session.refresh(db_task)

    # Return task with Phase V fields
    now = datetime.now(timezone.utc)
    return TaskResponse.from_task(db_task, now)

@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, current_user_id: int = Depends(get_current_user_id), session: Session = Depends(get_session_dep)):
    """Delete a specific task by ID for the authenticated user"""
    task = session.get(Task, task_id)

    # Check if task exists and belongs to current user
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found"
        )

    if task.user_id != current_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this task"
        )

    session.delete(task)
    session.commit()

    return