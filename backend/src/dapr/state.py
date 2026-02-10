"""
Dapr State Store Integration Module

This module provides integration with Dapr State Store building block.
Uses PostgreSQL as the backing state store via Dapr component.
"""

import httpx
import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

# Dapr sidecar HTTP endpoint
DAPR_HTTP_PORT = 3500
DAPR_BASE_URL = f"http://localhost:{DAPR_HTTP_PORT}"


class DaprStateClient:
    """Client for interacting with Dapr State Store"""

    def __init__(self, store_name: str = "statestore-postgresql"):
        self.store_name = store_name
        self.base_url = DAPR_BASE_URL

    async def save_state(
        self,
        key: str,
        value: Any,
        metadata: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Save state to Dapr State Store

        Args:
            key: State key
            value: State value (will be JSON serialized)
            metadata: Optional metadata

        Returns:
            bool: True if saved successfully
        """
        url = f"{self.base_url}/v1.0/state/{self.store_name}"

        state_data = [
            {
                "key": key,
                "value": value,
                "metadata": metadata or {}
            }
        ]

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    url,
                    json=state_data,
                    headers={"Content-Type": "application/json"}
                )

                if response.status_code in [200, 201, 204]:
                    logger.info(f"State saved successfully: {key}")
                    return True
                else:
                    logger.error(
                        f"Failed to save state: {response.status_code}",
                        extra={"key": key, "response": response.text}
                    )
                    return False

        except Exception as e:
            logger.error(f"Error saving state: {str(e)}", extra={"key": key})
            return False

    async def get_state(self, key: str) -> Optional[Any]:
        """
        Get state from Dapr State Store

        Args:
            key: State key

        Returns:
            State value or None if not found
        """
        url = f"{self.base_url}/v1.0/state/{self.store_name}/{key}"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url)

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 204:
                    return None
                else:
                    logger.error(
                        f"Failed to get state: {response.status_code}",
                        extra={"key": key}
                    )
                    return None

        except Exception as e:
            logger.error(f"Error getting state: {str(e)}", extra={"key": key})
            return None

    async def delete_state(self, key: str) -> bool:
        """
        Delete state from Dapr State Store

        Args:
            key: State key

        Returns:
            bool: True if deleted successfully
        """
        url = f"{self.base_url}/v1.0/state/{self.store_name}/{key}"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.delete(url)

                if response.status_code in [200, 204]:
                    logger.info(f"State deleted successfully: {key}")
                    return True
                else:
                    logger.error(
                        f"Failed to delete state: {response.status_code}",
                        extra={"key": key}
                    )
                    return False

        except Exception as e:
            logger.error(f"Error deleting state: {str(e)}", extra={"key": key})
            return False


# Singleton instance
_state_client: Optional[DaprStateClient] = None


def get_state_client() -> DaprStateClient:
    """Get or create the Dapr State client singleton"""
    global _state_client
    if _state_client is None:
        _state_client = DaprStateClient()
    return _state_client
