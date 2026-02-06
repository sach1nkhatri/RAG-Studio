"""
Repository interfaces - domain layer.
Define contracts for data access without implementation details.
"""
from abc import ABC, abstractmethod
from typing import Optional, List
from .entities import Document, IngestionJob, Bot


class DocumentRepository(ABC):
    """Repository interface for document operations."""
    
    @abstractmethod
    def create(self, bot_id: str, name: str) -> Optional[str]:
        """Create document. Returns document ID."""
        pass
    
    @abstractmethod
    def get_by_id(self, doc_id: str) -> Optional[Document]:
        """Get document by ID."""
        pass
    
    @abstractmethod
    def update(self, doc_id: str, **fields) -> bool:
        """Update document fields."""
        pass
    
    @abstractmethod
    def get_by_bot(self, bot_id: str) -> List[Document]:
        """Get all documents for a bot."""
        pass


class IngestionJobRepository(ABC):
    """Repository interface for ingestion job operations."""
    
    @abstractmethod
    def create(
        self,
        job_id: str,
        bot_id: str,
        document_id: str,
        filename: str,
        file_type: str,
        file_size: int,
        compute_mode: str
    ) -> Optional[IngestionJob]:
        """Create ingestion job. Returns job entity."""
        pass
    
    @abstractmethod
    def get_by_id(self, job_id: str) -> Optional[IngestionJob]:
        """Get ingestion job by ID."""
        pass
    
    @abstractmethod
    def update(self, job_id: str, **fields) -> bool:
        """Update ingestion job fields."""
        pass


class BotRepository(ABC):
    """Repository interface for bot operations."""
    
    @abstractmethod
    def get_by_id(self, bot_id: str) -> Optional[Bot]:
        """Get bot by ID."""
        pass
    
    @abstractmethod
    def update(self, bot_id: str, **fields) -> bool:
        """Update bot fields."""
        pass
