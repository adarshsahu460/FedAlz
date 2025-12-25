"""
Services Package
================

Business logic for hospital-side processing.
"""

from .federated_client import FederatedClient, get_federated_client

__all__ = ["FederatedClient", "get_federated_client"]
