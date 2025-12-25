"""
Federated Client Service
========================

Handles communication with the central federated server.

This service:
1. Manages hospital authentication with the federated server
2. Submits 8D latent vectors (NEVER raw MRI data)
3. Handles token refresh and error recovery

PRIVACY GUARANTEE:
-----------------
Only 8D PCA-reduced latent vectors are transmitted.
Raw MRI images and 32D autoencoder outputs stay local.

Author: QuantumFed Team
"""

import httpx
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime
import asyncio

from ..config import settings

logger = logging.getLogger(__name__)


class FederatedClient:
    """
    Client for communicating with the federated server.
    
    Handles:
    - Hospital registration
    - Authentication (JWT tokens)
    - Latent vector submission (ONLY 8D vectors)
    - Statistics retrieval
    """
    
    def __init__(
        self,
        server_url: str = None,
        timeout: float = 30.0
    ):
        """
        Initialize the federated client.
        
        Args:
            server_url: URL of the federated server
            timeout: Request timeout in seconds
        """
        self.server_url = (server_url or settings.FEDERATED_SERVER_URL).rstrip("/")
        self.api_base = f"{self.server_url}/api/{settings.FEDERATED_API_VERSION}"
        self.timeout = timeout
        
        # Authentication state
        self.access_token: Optional[str] = settings.ACCESS_TOKEN or None
        self.refresh_token: Optional[str] = settings.REFRESH_TOKEN or None
        self.hospital_id: Optional[str] = settings.HOSPITAL_ID or None
        
        # HTTP client
        self._client: Optional[httpx.AsyncClient] = None
        
        logger.info(f"Federated client initialized: {self.server_url}")
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True
            )
        return self._client
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        if self.access_token:
            return {"Authorization": f"Bearer {self.access_token}"}
        return {}
    
    async def close(self):
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    # =========================================================================
    # Authentication Methods
    # =========================================================================
    
    async def register(
        self,
        hospital_name: str,
        email: str,
        password: str,
        location: str = None
    ) -> Dict[str, Any]:
        """
        Register a new hospital with the federated server.
        
        Args:
            hospital_name: Official name of the hospital
            email: Administrator email
            password: Secure password
            location: Hospital location
            
        Returns:
            Registration response with hospital ID
        """
        client = await self._get_client()
        
        payload = {
            "hospital_name": hospital_name,
            "email": email,
            "password": password,
            "location": location
        }
        
        try:
            response = await client.post(
                f"{self.api_base}/auth/register",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            self.hospital_id = result.get("id")
            
            logger.info(f"Hospital registered: {hospital_name} (ID: {self.hospital_id})")
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Registration failed: {e.response.text}")
            raise
    
    async def login(self, email: str, password: str) -> Dict[str, Any]:
        """
        Login to the federated server.
        
        Args:
            email: Hospital email
            password: Password
            
        Returns:
            Token response with access and refresh tokens
        """
        client = await self._get_client()
        
        payload = {
            "email": email,
            "password": password
        }
        
        try:
            response = await client.post(
                f"{self.api_base}/auth/login/json",
                json=payload
            )
            response.raise_for_status()
            
            result = response.json()
            self.access_token = result.get("access_token")
            self.refresh_token = result.get("refresh_token")
            
            logger.info("Successfully logged in to federated server")
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Login failed: {e.response.text}")
            raise
    
    async def refresh_tokens(self) -> bool:
        """
        Refresh the access token using the refresh token.
        
        Returns:
            True if refresh successful, False otherwise
        """
        if not self.refresh_token:
            logger.warning("No refresh token available")
            return False
        
        client = await self._get_client()
        
        try:
            response = await client.post(
                f"{self.api_base}/auth/refresh",
                json={"refresh_token": self.refresh_token}
            )
            response.raise_for_status()
            
            result = response.json()
            self.access_token = result.get("access_token")
            self.refresh_token = result.get("refresh_token")
            
            logger.info("Tokens refreshed successfully")
            return True
            
        except httpx.HTTPStatusError:
            logger.error("Token refresh failed")
            return False
    
    async def get_profile(self) -> Dict[str, Any]:
        """Get current hospital profile."""
        client = await self._get_client()
        
        response = await client.get(
            f"{self.api_base}/auth/me",
            headers=self._get_auth_headers()
        )
        response.raise_for_status()
        
        result = response.json()
        self.hospital_id = result.get("id")
        
        return result
    
    # =========================================================================
    # Latent Vector Submission
    # =========================================================================
    
    async def submit_latent_vector(
        self,
        patient_hash: str,
        latent_vector: List[float],
        label: str,
        metadata: Dict[str, Any] = None,
        autoencoder_version: str = None,
        pca_explained_variance: float = None
    ) -> Dict[str, Any]:
        """
        Submit a single latent vector to the federated server.
        
        PRIVACY GUARANTEE:
        This method ONLY transmits the 8D PCA-reduced latent vector.
        NO raw MRI data or intermediate representations are sent.
        
        Args:
            patient_hash: SHA-256 hash of patient ID
            latent_vector: 8D PCA-reduced latent vector
            label: Classification label (CN or EMCI)
            metadata: Optional non-sensitive metadata
            autoencoder_version: Version of autoencoder used
            pca_explained_variance: PCA explained variance ratio
            
        Returns:
            Submission response
        """
        if not self.access_token:
            raise RuntimeError("Not authenticated. Call login() first.")
        
        # Validate vector dimension
        if len(latent_vector) != settings.PCA_OUTPUT_DIM:
            raise ValueError(
                f"Invalid vector dimension: {len(latent_vector)} != {settings.PCA_OUTPUT_DIM}"
            )
        
        client = await self._get_client()
        
        payload = {
            "patient_id": patient_hash,
            "latent_vector": latent_vector,
            "label": label,
            "metadata": metadata or {},
            "autoencoder_version": autoencoder_version,
            "pca_explained_variance": pca_explained_variance
        }
        
        try:
            response = await client.post(
                f"{self.api_base}/latent/submit",
                json=payload,
                headers=self._get_auth_headers()
            )
            response.raise_for_status()
            
            result = response.json()
            
            logger.info(
                f"Latent vector submitted: patient={patient_hash[:8]}..., "
                f"label={label}, id={result.get('id')}"
            )
            
            return result
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 401:
                # Try to refresh token and retry
                if await self.refresh_tokens():
                    return await self.submit_latent_vector(
                        patient_hash, latent_vector, label, metadata,
                        autoencoder_version, pca_explained_variance
                    )
            logger.error(f"Submission failed: {e.response.text}")
            raise
    
    async def submit_batch(
        self,
        submissions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Submit a batch of latent vectors.
        
        Args:
            submissions: List of submission dictionaries, each containing:
                - patient_id: Hashed patient ID
                - latent_vector: 8D vector
                - label: CN or EMCI
                
        Returns:
            Batch submission response
        """
        if not self.access_token:
            raise RuntimeError("Not authenticated. Call login() first.")
        
        client = await self._get_client()
        
        payload = {"vectors": submissions}
        
        try:
            response = await client.post(
                f"{self.api_base}/latent/submit/batch",
                json=payload,
                headers=self._get_auth_headers()
            )
            response.raise_for_status()
            
            result = response.json()
            
            logger.info(
                f"Batch submitted: {result.get('successful')}/{result.get('total_submitted')} successful"
            )
            
            return result
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Batch submission failed: {e.response.text}")
            raise
    
    async def submit_from_pipeline_result(
        self,
        pipeline_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Submit a result from the local processing pipeline.
        
        Convenience method that takes the output of LocalProcessingPipeline
        and submits it to the federated server.
        
        Args:
            pipeline_result: Output from LocalProcessingPipeline.process_image()
            
        Returns:
            Submission response
        """
        return await self.submit_latent_vector(
            patient_hash=pipeline_result["patient_hash"],
            latent_vector=pipeline_result["latent_vector"],
            label=pipeline_result["label"],
            metadata=pipeline_result.get("metadata"),
            autoencoder_version=pipeline_result["metadata"].get("autoencoder_version"),
            pca_explained_variance=pipeline_result["metadata"].get("pca_explained_variance")
        )
    
    # =========================================================================
    # Statistics and Monitoring
    # =========================================================================
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get federated statistics across all hospitals."""
        if not self.access_token:
            raise RuntimeError("Not authenticated. Call login() first.")
        
        client = await self._get_client()
        
        response = await client.get(
            f"{self.api_base}/latent/statistics",
            headers=self._get_auth_headers()
        )
        response.raise_for_status()
        
        return response.json()
    
    async def get_my_submissions(self) -> Dict[str, Any]:
        """Get this hospital's submission statistics."""
        if not self.access_token:
            raise RuntimeError("Not authenticated. Call login() first.")
        
        client = await self._get_client()
        
        response = await client.get(
            f"{self.api_base}/latent/my-submissions",
            headers=self._get_auth_headers()
        )
        response.raise_for_status()
        
        return response.json()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check federated server health."""
        client = await self._get_client()
        
        try:
            response = await client.get(f"{self.server_url}/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {"status": "unreachable", "error": str(e)}
    
    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        return self.access_token is not None


# Singleton client instance
_federated_client: Optional[FederatedClient] = None


def get_federated_client() -> FederatedClient:
    """Get or create the federated client singleton."""
    global _federated_client
    if _federated_client is None:
        _federated_client = FederatedClient()
    return _federated_client
