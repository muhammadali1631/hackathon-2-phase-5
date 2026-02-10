"""
Dapr Jobs API Integration Module

This module provides integration with Dapr Scheduler/Jobs API for exact-time scheduling.
Used for scheduling reminder notifications at specific times.
"""

import httpx
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Dapr sidecar HTTP endpoint
DAPR_HTTP_PORT = 3500
DAPR_BASE_URL = f"http://localhost:{DAPR_HTTP_PORT}"


class DaprJobsClient:
    """Client for scheduling jobs via Dapr Jobs API"""

    def __init__(self):
        self.base_url = DAPR_BASE_URL

    async def schedule_job(
        self,
        job_name: str,
        due_time: str,
        callback_url: str,
        callback_method: str = "POST",
        data: Optional[Dict[str, Any]] = None,
        repeats: int = 1
    ) -> bool:
        """
        Schedule a job with Dapr Jobs API

        Args:
            job_name: Unique job identifier (e.g., "reminder-{task_id}")
            due_time: ISO 8601 timestamp when job should execute
            callback_url: URL to call when job is due (e.g., "http://backend-service:8000/api/reminders/callback")
            callback_method: HTTP method for callback (default: POST)
            data: Optional data to pass to callback
            repeats: Number of times to repeat (1 for one-time jobs)

        Returns:
            bool: True if scheduled successfully
        """
        url = f"{self.base_url}/v1.0-alpha1/jobs/{job_name}"

        job_spec = {
            "schedule": "@every 1s",  # Required but not used for one-time jobs
            "repeats": repeats,
            "dueTime": due_time,
            "data": data or {},
            "callback": {
                "method": callback_method,
                "url": callback_url
            }
        }

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    url,
                    json=job_spec,
                    headers={"Content-Type": "application/json"}
                )

                if response.status_code in [200, 201, 204]:
                    logger.info(
                        f"Job scheduled successfully",
                        extra={
                            "job_name": job_name,
                            "due_time": due_time,
                            "callback_url": callback_url
                        }
                    )
                    return True
                else:
                    logger.error(
                        f"Failed to schedule job: {response.status_code}",
                        extra={
                            "job_name": job_name,
                            "status_code": response.status_code,
                            "response": response.text
                        }
                    )
                    return False

        except httpx.TimeoutException:
            logger.error(f"Timeout scheduling job: {job_name}")
            return False
        except Exception as e:
            logger.error(
                f"Error scheduling job: {str(e)}",
                extra={"job_name": job_name, "error": str(e)}
            )
            return False

    async def delete_job(self, job_name: str) -> bool:
        """
        Delete a scheduled job

        Args:
            job_name: Job identifier to delete

        Returns:
            bool: True if deleted successfully
        """
        url = f"{self.base_url}/v1.0-alpha1/jobs/{job_name}"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.delete(url)

                if response.status_code in [200, 204]:
                    logger.info(f"Job deleted successfully: {job_name}")
                    return True
                else:
                    logger.error(
                        f"Failed to delete job: {response.status_code}",
                        extra={"job_name": job_name, "status_code": response.status_code}
                    )
                    return False

        except Exception as e:
            logger.error(
                f"Error deleting job: {str(e)}",
                extra={"job_name": job_name, "error": str(e)}
            )
            return False

    async def get_job(self, job_name: str) -> Optional[Dict[str, Any]]:
        """
        Get job details

        Args:
            job_name: Job identifier

        Returns:
            Job details or None if not found
        """
        url = f"{self.base_url}/v1.0-alpha1/jobs/{job_name}"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url)

                if response.status_code == 200:
                    return response.json()
                else:
                    logger.warning(f"Job not found: {job_name}")
                    return None

        except Exception as e:
            logger.error(
                f"Error getting job: {str(e)}",
                extra={"job_name": job_name, "error": str(e)}
            )
            return None


# Singleton instance
_jobs_client: Optional[DaprJobsClient] = None


def get_jobs_client() -> DaprJobsClient:
    """Get or create the Dapr Jobs client singleton"""
    global _jobs_client
    if _jobs_client is None:
        _jobs_client = DaprJobsClient()
    return _jobs_client


async def schedule_reminder(
    task_id: str,
    user_id: str,
    remind_at: str,
    callback_url: str = "http://backend-service:8000/api/reminders/callback"
) -> bool:
    """
    Convenience function to schedule a reminder for a task

    Args:
        task_id: Task ID
        user_id: User ID
        remind_at: ISO 8601 timestamp when reminder should fire
        callback_url: Callback URL (default: backend service)

    Returns:
        bool: True if scheduled successfully
    """
    client = get_jobs_client()
    job_name = f"reminder-{task_id}"
    data = {
        "task_id": task_id,
        "user_id": user_id
    }
    return await client.schedule_job(
        job_name=job_name,
        due_time=remind_at,
        callback_url=callback_url,
        data=data,
        repeats=1
    )
