"""
Bot repository implementation - infrastructure layer.
"""
from typing import Optional
from domain.repositories import BotRepository
from domain.entities import Bot
from infrastructure.database.db_client import DatabaseClient


class BotRepositoryImpl(BotRepository):
    """Implementation of BotRepository using DatabaseClient."""
    
    def __init__(self, db_client: DatabaseClient):
        self.db_client = db_client
    
    def get_by_id(self, bot_id: str, jwt_token: Optional[str] = None) -> Optional[Bot]:
        """Get bot by ID."""
        data = self.db_client.get_bot(bot_id, jwt_token)
        if not data:
            return None
        return Bot(
            id=data.get("id") or data.get("_id", bot_id),
            user_id=data.get("userId", ""),
            name=data.get("botName", ""),
            faiss_index_path=data.get("faissIndexPath"),
            system_prompt=data.get("systemPrompt"),
            tone=data.get("tone"),
            rules=data.get("rules")
        )
    
    def update(self, bot_id: str, jwt_token: Optional[str] = None, **fields) -> bool:
        """Update bot fields."""
        return self.db_client.update_bot(bot_id, fields, jwt_token)
