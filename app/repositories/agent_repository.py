from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.agent_conversation import AgentConversation, AgentMessage


async def create_conversation(db: AsyncSession, user_id: UUID, title: str) -> AgentConversation:
    conversation = AgentConversation(user_id=user_id, title=title, state={})
    db.add(conversation)
    await db.flush()
    return conversation


async def get_conversation(
    db: AsyncSession, user_id: UUID, conversation_id: UUID, *, lock: bool = False
) -> AgentConversation | None:
    statement = (
        select(AgentConversation)
        .options(selectinload(AgentConversation.messages))
        .where(AgentConversation.user_id == user_id, AgentConversation.id == conversation_id)
    )
    if lock:
        statement = statement.with_for_update()
    return await db.scalar(statement.execution_options(populate_existing=True))


async def list_conversations(db: AsyncSession, user_id: UUID, limit: int = 50) -> list[AgentConversation]:
    result = await db.scalars(
        select(AgentConversation)
        .where(AgentConversation.user_id == user_id)
        .order_by(AgentConversation.updated_at.desc(), AgentConversation.id)
        .limit(limit)
    )
    return list(result)


async def add_message(
    db: AsyncSession,
    conversation_id: UUID,
    role: str,
    content: str,
    metadata: dict | None = None,
) -> AgentMessage:
    message = AgentMessage(
        conversation_id=conversation_id,
        role=role,
        content=content,
        metadata_json=metadata or {},
    )
    db.add(message)
    await db.flush()
    return message


async def delete_conversation(db: AsyncSession, conversation: AgentConversation) -> None:
    await db.delete(conversation)
