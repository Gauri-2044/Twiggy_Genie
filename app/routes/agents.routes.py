"""Authenticated Genie agent and conversation endpoints."""

from fastapi import APIRouter, status

from controllers.agents import chat, delete_conversation, get_conversation, get_conversations
from schemas.agent import AgentChatRequest, AgentConversationDetail, AgentConversationResponse

router = APIRouter(prefix="/api/agent", tags=["Genie AI Agent"])
router.add_api_route(
    "/chat", chat, methods=["POST"], response_model=None, status_code=status.HTTP_200_OK
)
router.add_api_route(
    "/conversations", get_conversations, methods=["GET"], response_model=list[AgentConversationResponse]
)
router.add_api_route(
    "/conversations/{id}", get_conversation, methods=["GET"], response_model=AgentConversationDetail
)
router.add_api_route(
    "/conversations/{id}", delete_conversation, methods=["DELETE"], status_code=status.HTTP_204_NO_CONTENT
)
