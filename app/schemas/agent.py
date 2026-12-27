from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AgentChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    conversation_id: UUID | None = None
    message: str = Field(min_length=1, max_length=4000)


class AgentMessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    metadata: dict = Field(default_factory=dict, validation_alias="metadata_json")
    created_at: datetime
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class AgentConversationResponse(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AgentConversationDetail(AgentConversationResponse):
    messages: list[AgentMessageResponse]


class AgentChatAccepted(BaseModel):
    conversation_id: UUID
    stream_url: str
