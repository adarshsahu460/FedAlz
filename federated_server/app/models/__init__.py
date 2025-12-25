"""
Database Models Package
=======================

SQLAlchemy models for the federated server.
These models store ONLY:
- Hospital credentials and metadata
- 8-dimensional latent vectors (NEVER raw MRI data)
"""

from .database import Base, Hospital, LatentVector, get_db, init_db

__all__ = ["Base", "Hospital", "LatentVector", "get_db", "init_db"]
