import re
from datetime import datetime, timezone
from typing import Any

from models.agent_conversation import AgentConversation

_YES = re.compile(r"^(?:yes|y|yeah|yep|haan|ha|confirm|confirm order|place it|go ahead)[.! ]*$", re.I)
_NO = re.compile(r"^(?:no|n|nope|nahi|cancel|don't place it|do not place it)[.! ]*$", re.I)


def is_explicit_yes(message: str) -> bool:
    return bool(_YES.fullmatch(message.strip()))


def is_explicit_no(message: str) -> bool:
    return bool(_NO.fullmatch(message.strip()))


def set_state(conversation: AgentConversation, **updates: Any) -> None:
    conversation.state = {**(conversation.state or {}), **updates}


def pending_confirmation(conversation: AgentConversation) -> dict[str, Any] | None:
    value = (conversation.state or {}).get("pending_confirmation")
    if not isinstance(value, dict):
        return None
    expires = value.get("expires_at")
    try:
        if expires and datetime.fromisoformat(expires) <= datetime.now(timezone.utc):
            return None
    except (TypeError, ValueError):
        return None
    return value
