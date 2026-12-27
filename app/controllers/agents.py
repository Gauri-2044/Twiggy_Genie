from uuid import UUID

from fastapi import Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from agent.orchestrator import chat_events
from core.security import get_current_user, security
from db import get_db
from models.user import User
from repositories import agent_repository
from schemas.agent import AgentChatRequest, AgentConversationDetail, AgentConversationResponse
from services.transactions import commit_or_rollback


async def chat(
    payload: AgentChatRequest,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> StreamingResponse:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    if payload.conversation_id is not None:
        conversation = await agent_repository.get_conversation(db, user.id, payload.conversation_id)
        if conversation is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return StreamingResponse(
        chat_events(db, user, credentials.credentials, payload.message, payload.conversation_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def get_conversations(
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[AgentConversationResponse]:
    conversations = await agent_repository.list_conversations(db, user.id, limit)
    return [AgentConversationResponse.model_validate(item) for item in conversations]


async def get_conversation(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AgentConversationDetail:
    conversation = await agent_repository.get_conversation(db, user.id, id)
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return AgentConversationDetail.model_validate(conversation)


async def delete_conversation(
    id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Response:
    async with commit_or_rollback(db):
        conversation = await agent_repository.get_conversation(db, user.id, id)
        if conversation is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
        await agent_repository.delete_conversation(db, conversation)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
