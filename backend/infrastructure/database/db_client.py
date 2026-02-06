"""
Database service client - infrastructure layer.
Handles all communication with the Node.js database service.
"""
import logging
from typing import Dict, Any, Optional, List
import requests
from config.settings import DB_SERVICE_URL, DB_SERVICE_KEY

logger = logging.getLogger(__name__)


class DatabaseClient:
    """Client for interacting with the database service."""
    
    def __init__(self, base_url: str = DB_SERVICE_URL, service_key: str = DB_SERVICE_KEY):
        self.base_url = base_url.rstrip("/")
        self.service_key = service_key
    
    def _headers(self, jwt_token: Optional[str] = None) -> Dict[str, str]:
        """Build request headers with JWT or service key."""
        headers = {}
        if jwt_token:
            headers["Authorization"] = f"Bearer {jwt_token}"
        elif self.service_key:
            headers["X-SERVICE-KEY"] = self.service_key
        return headers
    
    # Bot operations
    def get_bot(self, bot_id: str, jwt_token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get bot by ID."""
        try:
            resp = requests.get(
                f"{self.base_url}/bots/{bot_id}",
                headers=self._headers(jwt_token),
                timeout=6
            )
            if resp.status_code == 200:
                return resp.json()
        except requests.RequestException as e:
            logger.warning("Get bot %s failed: %s", bot_id, e)
        return None
    
    def update_bot(self, bot_id: str, fields: Dict[str, Any], jwt_token: Optional[str] = None) -> bool:
        """Update bot fields."""
        try:
            resp = requests.put(
                f"{self.base_url}/bots/{bot_id}",
                json=fields,
                headers=self._headers(jwt_token),
                timeout=10
            )
            return resp.status_code == 200
        except requests.RequestException as e:
            logger.warning("Update bot %s failed: %s", bot_id, e)
            return False
    
    # Document operations
    def create_document(self, bot_id: str, name: str, jwt_token: Optional[str] = None) -> Optional[str]:
        """Create document record. Returns document ID."""
        try:
            payload = {"botId": bot_id, "name": name, "status": "processing", "chunks": 0}
            resp = requests.post(
                f"{self.base_url}/documents",
                json=payload,
                headers=self._headers(jwt_token),
                timeout=10
            )
            if resp.status_code == 201:
                data = resp.json()
                return data.get("id") or data.get("_id")
        except requests.RequestException as e:
            logger.warning("Create document failed: %s", e)
        return None
    
    def get_document(self, doc_id: str, jwt_token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get document by ID."""
        try:
            resp = requests.get(
                f"{self.base_url}/documents/{doc_id}",
                headers=self._headers(jwt_token),
                timeout=6
            )
            if resp.status_code == 200:
                return resp.json()
        except requests.RequestException as e:
            logger.warning("Get document %s failed: %s", doc_id, e)
        return None
    
    def update_document(self, doc_id: str, fields: Dict[str, Any], jwt_token: Optional[str] = None) -> bool:
        """Update document fields."""
        try:
            resp = requests.put(
                f"{self.base_url}/documents/{doc_id}",
                json=fields,
                headers=self._headers(jwt_token),
                timeout=10
            )
            return resp.status_code == 200
        except requests.RequestException as e:
            logger.warning("Update document %s failed: %s", doc_id, e)
            return False
    
    def get_documents_for_bot(self, bot_id: str, jwt_token: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all documents for a bot."""
        try:
            resp = requests.get(
                f"{self.base_url}/documents/bot/{bot_id}",
                headers=self._headers(jwt_token),
                timeout=6
            )
            if resp.status_code == 200:
                data = resp.json()
                return data if isinstance(data, list) else []
        except requests.RequestException as e:
            logger.warning("Get documents for bot %s failed: %s", bot_id, e)
        return []
    
    # Ingestion job operations
    def create_ingestion_job(
        self,
        job_id: str,
        bot_id: str,
        document_id: str,
        filename: str,
        file_type: str,
        file_size: int,
        compute_mode: str,
        jwt_token: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Create ingestion job record."""
        try:
            payload = {
                "jobId": job_id,
                "botId": bot_id,
                "documentId": document_id,
                "filename": filename,
                "fileType": file_type,
                "fileSize": file_size,
                "computeMode": compute_mode,
                "status": "queued",
                "currentStage": "extract",
                "stageProgress": {},
                "artifacts": {},
                "metrics": {},
            }
            resp = requests.post(
                f"{self.base_url}/ingestion-jobs",
                json=payload,
                headers=self._headers(jwt_token),
                timeout=10
            )
            if resp.status_code == 201:
                return resp.json()
        except requests.RequestException as e:
            logger.warning("Create ingestion job failed: %s", e)
        return None
    
    def get_ingestion_job(self, job_id: str, jwt_token: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get ingestion job by ID."""
        try:
            resp = requests.get(
                f"{self.base_url}/ingestion-jobs/{job_id}",
                headers=self._headers(jwt_token),
                timeout=6
            )
            if resp.status_code == 200:
                return resp.json()
        except requests.RequestException as e:
            logger.warning("Get ingestion job %s failed: %s", job_id, e)
        return None
    
    def update_ingestion_job(
        self,
        job_id: str,
        fields: Dict[str, Any],
        jwt_token: Optional[str] = None
    ) -> bool:
        """Update ingestion job fields."""
        try:
            resp = requests.put(
                f"{self.base_url}/ingestion-jobs/{job_id}",
                json=fields,
                headers=self._headers(jwt_token),
                timeout=10
            )
            return resp.status_code == 200
        except requests.RequestException as e:
            logger.warning("Update ingestion job %s failed: %s", job_id, e)
            return False
