"""
Task Progress API Endpoints
Allows frontend to poll for task progress
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from celery.result import AsyncResult

from app.core.database import get_db
from app.models.user import User
from app.api.v1.auth import AuthDeps
from app.workers.celery_app import celery_app

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}/progress")
async def get_task_progress(
    task_id: str,
    current_user: User = Depends(AuthDeps.get_current_user),
):
    """
    Get progress of a Celery task.
    Used for upload progress tracking.
    """
    result = AsyncResult(task_id, app=celery_app)

    if result.state == 'PENDING':
        response = {
            'state': result.state,
            'current': 0,
            'total': 100,
            'percent': 0,
            'status': 'Pending...'
        }
    elif result.state == 'PROGRESS':
        response = {
            'state': result.state,
            'current': result.info.get('current', 0),
            'total': result.info.get('total', 100),
            'percent': result.info.get('percent', 0),
            'status': result.info.get('status', 'Processing...'),
            'metadata': {
                k: v for k, v in result.info.items()
                if k not in ['current', 'total', 'percent', 'status']
            }
        }
    elif result.state == 'SUCCESS':
        response = {
            'state': result.state,
            'current': 100,
            'total': 100,
            'percent': 100,
            'status': 'Complete',
            'result': result.result
        }
    elif result.state == 'FAILURE':
        response = {
            'state': result.state,
            'current': 0,
            'total': 100,
            'percent': 0,
            'status': 'Failed',
            'error': str(result.info)
        }
    else:
        response = {
            'state': result.state,
            'status': str(result.state)
        }

    return response


@router.delete("/{task_id}")
async def cancel_task(
    task_id: str,
    current_user: User = Depends(AuthDeps.get_current_user)
):
    """
    Cancel a running Celery task.
    """
    result = AsyncResult(task_id, app=celery_app)
    result.revoke(terminate=True)

    return {"message": "Task cancelled", "task_id": task_id}
