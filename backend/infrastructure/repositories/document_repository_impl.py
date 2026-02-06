"""
Document repository implementation - infrastructure layer.
Implements domain repository interface using database client.
"""
from typing import Optional, List
from domain.repositories import DocumentRepository
from domain.entities import Document
from infrastructure.database.db_client import DatabaseClient


class DocumentRepositoryImpl(DocumentRepository):
    """Implementation of DocumentRepository using DatabaseClient."""
    
    def __init__(self, db_client: DatabaseClient):
        self.db_client = db_client
    
    def create(self, bot_id: str, name: str, jwt_token: Optional[str] = None) -> Optional[str]:
        """Create document. Returns document ID."""
        return self.db_client.create_document(bot_id, name, jwt_token)
    
    def get_by_id(self, doc_id: str, jwt_token: Optional[str] = None) -> Optional[Document]:
        """Get document by ID."""
        data = self.db_client.get_document(doc_id, jwt_token)
        if not data:
            return None
        return Document(
            id=data.get("id") or data.get("_id", ""),
            bot_id=data.get("botId", ""),
            name=data.get("name", ""),
            status=data.get("status", "processing"),
            chunks=data.get("chunks", 0),
            index_path=data.get("indexPath"),
            error=data.get("error"),
            meta=data.get("meta", {})
        )
    
    def update(self, doc_id: str, jwt_token: Optional[str] = None, **fields) -> bool:
        """Update document fields."""
        return self.db_client.update_document(doc_id, fields, jwt_token)
    
    def get_by_bot(self, bot_id: str, jwt_token: Optional[str] = None) -> List[Document]:
        """Get all documents for a bot."""
        data_list = self.db_client.get_documents_for_bot(bot_id, jwt_token)
        return [
            Document(
                id=d.get("id") or d.get("_id", ""),
                bot_id=d.get("botId", ""),
                name=d.get("name", ""),
                status=d.get("status", "processing"),
                chunks=d.get("chunks", 0),
                index_path=d.get("indexPath"),
                error=d.get("error"),
                meta=d.get("meta", {})
            )
            for d in data_list
        ]
