"""
Dapr Secrets Integration Module

This module provides integration with Dapr Secrets building block.
Uses Kubernetes Secrets as the backing secret store via Dapr component.
"""

import httpx
import json
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# Dapr sidecar HTTP endpoint
DAPR_HTTP_PORT = 3500
DAPR_BASE_URL = f"http://localhost:{DAPR_HTTP_PORT}"


class DaprSecretsClient:
    """Client for retrieving secrets via Dapr Secrets building block"""

    def __init__(self, secret_store_name: str = "kubernetes-secrets"):
        self.secret_store_name = secret_store_name
        self.base_url = DAPR_BASE_URL

    async def get_secret(self, secret_name: str, key: Optional[str] = None) -> Optional[str]:
        """
        Get a secret from Dapr Secrets Store

        Args:
            secret_name: Name of the Kubernetes secret
            key: Optional key within the secret (if not provided, returns all keys)

        Returns:
            Secret value or None if not found
        """
        url = f"{self.base_url}/v1.0/secrets/{self.secret_store_name}/{secret_name}"
        
        if key:
            url += f"?metadata.key={key}"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url)

                if response.status_code == 200:
                    secrets = response.json()
                    
                    if key:
                        return secrets.get(key)
                    else:
                        return secrets
                else:
                    logger.error(
                        f"Failed to get secret: {response.status_code}",
                        extra={
                            "secret_name": secret_name,
                            "key": key
                        }
                    )
                    return None

        except Exception as e:
            logger.error(
                f"Error getting secret: {str(e)}",
                extra={"secret_name": secret_name, "key": key}
            )
            return None

    async def get_bulk_secrets(self, secret_name: str) -> Optional[Dict[str, str]]:
        """
        Get all keys from a secret

        Args:
            secret_name: Name of the Kubernetes secret

        Returns:
            Dictionary of all secret keys and values
        """
        url = f"{self.base_url}/v1.0/secrets/{self.secret_store_name}/{secret_name}/bulk"

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(url)

                if response.status_code == 200:
                    return response.json()
                else:
                    logger.error(
                        f"Failed to get bulk secrets: {response.status_code}",
                        extra={"secret_name": secret_name}
                    )
                    return None

        except Exception as e:
            logger.error(
                f"Error getting bulk secrets: {str(e)}",
                extra={"secret_name": secret_name}
            )
            return None


# Singleton instance
_secrets_client: Optional[DaprSecretsClient] = None


def get_secrets_client() -> DaprSecretsClient:
    """Get or create the Dapr Secrets client singleton"""
    global _secrets_client
    if _secrets_client is None:
        _secrets_client = DaprSecretsClient()
    return _secrets_client


async def get_app_secret(key: str) -> Optional[str]:
    """
    Convenience function to get a secret from app-secrets

    Args:
        key: Secret key (e.g., "COHERE_API_KEY", "BETTER_AUTH_SECRET")

    Returns:
        Secret value or None
    """
    client = get_secrets_client()
    return await client.get_secret("app-secrets", key)
