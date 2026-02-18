"""Analytics service for computing deterministic productivity metrics.

Fetches all tasks for the authenticated user in a single indexed query
and computes 8 metrics via Python-side aggregation. The AI never
computes core metrics — this service is the sole source of truth.
"""

import calendar
from collections import Counter
from datetime import datetime, timedelta

from sqlmodel import Session, select

from app.core.config import settings
from app.models.task import Task
from app.schemas.insights import ProductivityMetrics


class InsightsService:
    """Service class for productivity analytics computation.

    All operations are scoped to a specific user to enforce isolation.
    Follows the same pattern as TaskService.
    """

    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def compute_metrics(self) -> ProductivityMetrics:
        """Compute all 8 deterministic productivity metrics.

        Fetches all user tasks in a single query and computes metrics
        in Python. All queries are filtered by user_id (FR-010).

        Returns:
            ProductivityMetrics with all 8 fields populated.
        """
        statement = select(Task).where(Task.user_id == self.user_id)
        tasks = list(self.session.exec(statement).all())

        now = datetime.utcnow()

        # FR-001: Total task count
        total_tasks = len(tasks)

        # FR-002: Completed task count
        completed_tasks = sum(1 for t in tasks if t.is_completed)

        # FR-003: Pending task count
        pending_tasks = total_tasks - completed_tasks

        # FR-004: Overdue task count (pending tasks older than threshold)
        threshold_days = settings.insights_overdue_threshold_days
        overdue_tasks = sum(
            1
            for t in tasks
            if not t.is_completed
            and (now - t.created_at).days > threshold_days
        )

        # FR-005: Completion rate
        completion_rate = (
            (completed_tasks / total_tasks) * 100.0 if total_tasks > 0 else 0.0
        )

        # FR-006: Average completion time in days
        completed = [t for t in tasks if t.is_completed]
        if completed:
            total_seconds = sum(
                (t.updated_at - t.created_at).total_seconds() for t in completed
            )
            average_completion_time_days = round(
                total_seconds / len(completed) / 86400.0, 2
            )
        else:
            average_completion_time_days = 0.0

        # FR-007: Tasks created per day within trend window
        window_days = settings.insights_trend_window_days
        window_start = now - timedelta(days=window_days)
        tasks_in_window = sum(1 for t in tasks if t.created_at >= window_start)
        tasks_per_day = round(tasks_in_window / window_days, 2) if window_days > 0 else 0.0

        # FR-008: Most active weekday
        if tasks:
            weekday_counts = Counter(t.created_at.weekday() for t in tasks)
            most_common_day = weekday_counts.most_common(1)[0][0]
            most_active_weekday = calendar.day_name[most_common_day]
        else:
            most_active_weekday = "None"

        return ProductivityMetrics(
            total_tasks=total_tasks,
            completed_tasks=completed_tasks,
            pending_tasks=pending_tasks,
            overdue_tasks=overdue_tasks,
            completion_rate=round(completion_rate, 1),
            average_completion_time_days=average_completion_time_days,
            tasks_per_day=tasks_per_day,
            most_active_weekday=most_active_weekday,
        )
