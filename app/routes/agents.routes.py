"""Genie AI agent endpoints.

API root: /api/agent

POST   /api/agent/chat                 Send a message and stream a response
GET    /api/agent/conversations        Get conversations
GET    /api/agent/conversations/{id}   Load a conversation
DELETE /api/agent/conversations/{id}   Delete a conversation
"""

from fastapi import APIRouter, status

from controllers.agents import (
    chat,
    delete_conversation,
    get_conversation,
    get_conversations,
)

router = APIRouter(prefix="/api/agent", tags=["Genie AI Agent"])

router.add_api_route(
    "/chat", chat, methods=["POST"], status_code=status.HTTP_501_NOT_IMPLEMENTED
)
router.add_api_route(
    "/conversations",
    get_conversations,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/conversations/{id}",
    get_conversation,
    methods=["GET"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)
router.add_api_route(
    "/conversations/{id}",
    delete_conversation,
    methods=["DELETE"],
    status_code=status.HTTP_501_NOT_IMPLEMENTED,
)