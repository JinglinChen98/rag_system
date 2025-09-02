from typing import List, Optional
from sqlalchemy.orm import Session
import model
from config import config
from datetime import datetime


class MemoryManager:
    """对话记忆管理器"""

    def __init__(self, db: Session):
        self.db = db

    def get_conversation_history(self, session_id: str, max_messages: int = 5) -> List[dict]:
        """获取对话历史"""
        conversation = self.db.query(model.Conversation).filter(
            model.Conversation.session_id == session_id
        ).first()

        if not conversation:
            return []

        messages = self.db.query(model.Message).filter(
            model.Message.conversation_id == conversation.id
        ).order_by(model.Message.created_at.desc()).limit(max_messages * 2).all()

        # 转换为OpenAI格式的消息
        history = []
        for msg in reversed(messages):  # 按时间顺序
            history.append({"role": msg.role, "content": msg.content})

        return history

    def save_message(self, session_id: str, role: str, content: str,
                     user_id: int, title: Optional[str] = None) -> model.Conversation:
        """保存消息到数据库"""
        # 查找或创建会话
        conversation = self.db.query(model.Conversation).filter(
            model.Conversation.session_id == session_id,
            model.Conversation.user_id == user_id
        ).first()

        if not conversation:
            conversation = model.Conversation(
                session_id=session_id,
                user_id=user_id,
                title=title or content[:50] + "..." if len(content) > 50 else content
            )
            self.db.add(conversation)
            self.db.commit()
            self.db.refresh(conversation)

        # 创建消息
        message = model.Message(
            conversation_id=conversation.id,
            role=role,
            content=content
        )
        self.db.add(message)
        self.db.commit()

        return conversation

    def get_user_context_limit(self) -> int:
        return config.MAX_CONVERSATION_HISTORY
