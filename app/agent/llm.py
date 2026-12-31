from typing import Any
import logging

import httpx

from config import settings

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    pass


class OpenAICompatibleLLM:
    """Async tool-calling adapter for OpenAI-compatible chat completion APIs."""

    async def complete(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        if not settings.AGENT_LLM_API_KEY:
            raise LLMError("The agent model is not configured on this server.")
        url = f"{settings.AGENT_LLM_BASE_URL.rstrip('/')}/chat/completions"
        body: dict[str, Any] = {
            "model": settings.AGENT_LLM_MODEL,
            "messages": messages,
            "temperature": settings.AGENT_LLM_TEMPERATURE,
            "max_tokens": 1200,
        }
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto" #LLM select tools automatically, or "none" to disable tool-calling
        try:
            async with httpx.AsyncClient(timeout=settings.AGENT_LLM_TIMEOUT_SECONDS) as client:
                response = await client.post(
                    url,
                    json=body,
                    headers={"Authorization": f"Bearer {settings.AGENT_LLM_API_KEY}"},
                )
                response.raise_for_status()
                payload = response.json()
        except httpx.TimeoutException:
            raise LLMError("The agent model timed out. Please try again.") from None
        except httpx.HTTPStatusError as error:
            status = error.response.status_code
            logger.warning("Gemini chat completion returned HTTP %s for model %s", status, settings.AGENT_LLM_MODEL)
            if status == 429:
                raise LLMError("The agent model is busy. Please try again shortly.") from None
            if status in {401, 403}:
                raise LLMError("The agent model rejected its API credentials. Check the backend model API key.") from None
            if status == 404:
                raise LLMError(f"The configured agent model '{settings.AGENT_LLM_MODEL}' was not found. Check LLM_MODEL on the backend.") from None
            if status == 400:
                raise LLMError("The agent model rejected this request. Check its model setting and tool-call configuration.") from None
            raise LLMError("The agent model could not complete this request.") from None
        except (httpx.HTTPError, ValueError):
            raise LLMError("The agent model is unavailable or returned invalid data.") from None
        try:
            message = payload["choices"][0]["message"]
            #check the type of message
            if not isinstance(message, dict):
                raise TypeError
            return {"message": message, "usage": payload.get("usage", {})}
        except (KeyError, IndexError, TypeError):
            raise LLMError("The agent model returned an invalid response.") from None
