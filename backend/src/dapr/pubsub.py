"""
Dapr Pub/Sub Integration Module

This module provides integration with Dapr Pub/Sub building block for event publishing.
Uses Dapr HTTP API to publish events to Kafka via the kafka-pubsub component.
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


class DaprPubSubClient:
    """Client for publishing events via Dapr Pub/Sub"""

    def __init__(self, pubsub_name: str = "kafka-pubsub"):
        self.pubsub_name = pubsub_name
        self.base_url = DAPR_BASE_URL

    async def publish_event(
        self,
        topic: str,
        event_data: Dict[str, Any],
        metadata: Optional[Dict[str, str]] = None
    ) -> bool:
        """
        Publish an event to a Kafka topic via Dapr Pub/Sub

        Args:
            topic: Kafka topic name (e.g., "task-events", "reminders")
            event_data: Event payload (must include event_id, event_type, etc.)
            metadata: Optional metadata for the event

        Returns:
            bool: True if published successfully, False otherwise
        """
        url = f"{self.base_url}/v1.0/publish/{self.pubsub_name}/{topic}"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.post(
                    url,
                    json=event_data,
                    headers={"Content-Type": "application/json"}
                )

                if response.status_code == 200:
                    logger.info(
                        f"Event published successfully",
                        extra={
                            "event_id": event_data.get("event_id"),
                            "event_type": event_data.get("event_type"),
                            "topic": topic,
                            "timestamp": datetime.utcnow().isoformat()
                        }
                    )
                    return True
                else:
                    logger.error(
                        f"Failed to publish event: {response.status_code}",
                        extra={
                            "event_id": event_data.get("event_id"),
                            "event_type": event_data.get("event_type"),
                            "topic": topic,
                            "status_code": response.status_code,
                            "response": response.text
                        }
                    )
                    return False

        except httpx.TimeoutException:
            logger.error(
                f"Timeout publishing event to topic {topic}",
                extra={
                    "event_id": event_data.get("event_id"),
                    "event_type": event_data.get("event_type"),
                    "topic": topic
                }
            )
            return False
        except Exception as e:
            logger.error(
                f"Error publishing event: {str(e)}",
                extra={
                    "event_id": event_data.get("event_id"),
                    "event_type": event_data.get("event_type"),
                    "topic": topic,
                    "error": str(e)
                }
            )
            return False


# Singleton instance
_pubsub_client: Optional[DaprPubSubClient] = None


def get_pubsub_client() -> DaprPubSubClient:
    """Get or create the Dapr Pub/Sub client singleton"""
    global _pubsub_client
    if _pubsub_client is None:
        _pubsub_client = DaprPubSubClient()
    return _pubsub_client


async def publish_to_kafka(topic: str, event_data: Dict[str, Any]) -> bool:
    """
    Convenience function to publish an event to Kafka via Dapr

    Args:
        topic: Kafka topic name
        event_data: Event payload

    Returns:
        bool: True if published successfully
    """
    client = get_pubsub_client()
    return await client.publish_event(topic, event_data)
