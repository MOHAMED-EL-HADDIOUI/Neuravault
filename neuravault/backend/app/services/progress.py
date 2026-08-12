"""
Upload Progress Tracking
Celery task progress tracking for real-time upload feedback
"""

from celery import current_task
from typing import Optional, Dict, Any


class ProgressTracker:
    """Helper class for tracking task progress"""

    @staticmethod
    def update_progress(
        current: int,
        total: int,
        status: str = "processing",
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Update task progress

        Args:
            current: Current progress value
            total: Total progress value
            status: Status message
            metadata: Additional metadata (filename, stage, etc.)
        """
        if not current_task:
            return

        progress_data = {
            'current': current,
            'total': total,
            'percent': int((current / total) * 100) if total > 0 else 0,
            'status': status,
        }

        if metadata:
            progress_data.update(metadata)

        current_task.update_state(
            state='PROGRESS',
            meta=progress_data
        )

    @staticmethod
    def set_stage(stage: str, message: str = ""):
        """Set current processing stage"""
        ProgressTracker.update_progress(
            current=0,
            total=100,
            status=stage,
            metadata={'message': message}
        )
