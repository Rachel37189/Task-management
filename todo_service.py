# todo_service.py
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import List, Optional

@dataclass
class Task:
    id: int
    title: str
    done: bool = False

_tasks: List[Task] = []
_next_id: int = 1


def get_tasks():
    """Return all tasks."""
    return [asdict(t) for t in _tasks]


def add_task(title: str):
    """Add a new task and return it."""
    global _next_id
    task = Task(id=_next_id, title=title, done=False)
    _tasks.append(task)
    _next_id += 1
    return asdict(task)


def update_task(task_id: int, title: Optional[str] = None, done: Optional[bool] = None):
    """Update task fields and return updated task."""
    for t in _tasks:
        if t.id == task_id:
            if title is not None:
                t.title = title
            if done is not None:
                t.done = done
            return asdict(t)
    return {"error": "Task not found", "task_id": task_id}


def delete_task(task_id: int):
    """Delete a task by id and return success status."""
    global _tasks
    before = len(_tasks)
    _tasks = [t for t in _tasks if t.id != task_id]
    deleted = (len(_tasks) < before)
    return {"deleted": deleted, "task_id": task_id}
