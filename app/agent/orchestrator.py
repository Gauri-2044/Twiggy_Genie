import json
import logging
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from agent.context_builder import build_context
from agent.guardrails.input_guard import update_constraints, validate_message
from agent.guardrails.output_guard import guard_order_claims, sanitize_tool_data
from agent.guardrails.tool_guard import provider_tools, validate_arguments
from agent.llm import LLMError, OpenAICompatibleLLM
from agent.mcp_client import TwiggyMCPClient
from agent.prompts import SYSTEM_PROMPT
from agent.state import is_explicit_no, is_explicit_yes, pending_confirmation, set_state
from agent.streaming import sse
from agent.tool_executor import execute_tool
from config import settings
from models.agent_conversation import AgentConversation
from models.user import User
from repositories import agent_repository, cart_repository
from services.errors import InvalidResourceData, ResourceNotFound
from services.profile_service import get_profile
from services.transactions import commit_or_rollback

logger = logging.getLogger(__name__)


async def _save_state(db: AsyncSession, conversation: AgentConversation, **state: Any) -> None:
    async with commit_or_rollback(db):
        conversation.state = {**(conversation.state or {}), **state}


async def _save_message(
    db: AsyncSession,
    conversation_id: UUID,
    role: str,
    content: str,
    metadata: dict[str, Any] | None = None,
) -> None:
    async with commit_or_rollback(db):
        await agent_repository.add_message(db, conversation_id, role, content, metadata)


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _tool_trace_summary(name: str, result: Any) -> str:
    if name in {"search_dishes", "search_restaurants", "get_menu"}:
        data = result.get("data") if isinstance(result, dict) else None
        if isinstance(data, list):
            return f"Found {len(data)} matching results."
    return "Completed successfully."


async def _direct_confirmation(
    db: AsyncSession,
    user: User,
    conversation: AgentConversation,
    bearer_token: str,
    message: str,
) -> AsyncIterator[str]:
    pending = pending_confirmation(conversation)
    pending_action = (conversation.state or {}).get("pending_action")
    if pending_action:
        try:
            action_expiry = datetime.fromisoformat(pending_action.get("expires_at", ""))
            if action_expiry <= datetime.now(timezone.utc):
                pending_action = None
        except (TypeError, ValueError):
            pending_action = None
    if pending_action is None and (conversation.state or {}).get("pending_action"):
        await _save_state(db, conversation, pending_action=None)
    if is_explicit_no(message):
        if pending or pending_action:
            await _save_state(db, conversation, pending_confirmation=None, pending_action=None)
            answer = "Okay. I cleared the pending confirmation; no order was placed."
        else:
            answer = "There is no pending order action to cancel."
        await _save_message(db, conversation.id, "assistant", answer)
        yield sse("text_delta", {"text": answer})
        yield sse("message_end", {"conversation_id": str(conversation.id)})
        return
    if not is_explicit_yes(message):
        return
    if not pending and not pending_action:
        answer = "There is no active order preview to confirm. Ask me to preview your cart first."
        await _save_message(db, conversation.id, "assistant", answer)
        yield sse("text_delta", {"text": answer})
        yield sse("message_end", {"conversation_id": str(conversation.id)})
        return
    if pending_action:
        try:
            async with TwiggyMCPClient(bearer_token) as mcp:
                result = await mcp.call_tool("cancel_order", {"id": pending_action["order_id"]})
            if result["is_error"]:
                raise RuntimeError("The order could not be cancelled.")
            answer = "The cancellation request was accepted by the Commerce API."
            yield sse("tool_call_started", {"name": "cancel_order"})
            yield sse("tool_call_completed", {"name": "cancel_order", "summary": "Cancellation request accepted."})
            await _save_state(db, conversation, pending_action=None)
        except Exception:
            answer = "I couldn't cancel that order. Check its current status and try again."
        await _save_message(db, conversation.id, "assistant", answer)
        yield sse("text_delta", {"text": answer})
        yield sse("message_end", {"conversation_id": str(conversation.id)})
        return
    if pending is None:
        answer = "That order preview has expired. Please preview the cart again."
        await _save_state(db, conversation, pending_confirmation=None)
        await _save_message(db, conversation.id, "assistant", answer)
        yield sse("text_delta", {"text": answer})
        yield sse("message_end", {"conversation_id": str(conversation.id)})
        return
    extra = bool(pending.get("requires_extra_approval"))
    if extra and not pending.get("extra_approval_ready"):
        pending["extra_approval_ready"] = True
        await _save_state(db, conversation, pending_confirmation=pending)
        answer = f"This order is Rs {float(pending.get('total', 0)):.2f}, above Rs 2,000. Please confirm once more to place it."
        await _save_message(db, conversation.id, "assistant", answer)
        yield sse("confirmation_required", {"kind": "high_value_second_acknowledgement", "total": pending.get("total")})
        yield sse("text_delta", {"text": answer})
        yield sse("message_end", {"conversation_id": str(conversation.id)})
        return
    try:
        yield sse("tool_call_started", {"name": "place_order"})
        async with TwiggyMCPClient(bearer_token) as mcp:
            result = await mcp.call_tool(
                "place_order",
                {"confirmation_id": pending["confirmation_id"], "extra_approval": extra},
            )
        if result["is_error"]:
            raise RuntimeError("Commerce API did not accept the order")
        order = sanitize_tool_data(result.get("structured"))
        await _save_state(db, conversation, pending_confirmation=None)
        yield sse("tool_call_completed", {"name": "place_order", "summary": "Order placed successfully."})
        yield sse("order_placed", {"placed": True})
        answer = f"Your order was placed. The Commerce API reports status {order.get('status', 'unknown')}."
    except Exception:
        answer = "The Commerce API did not place the order. The preview may be expired or the cart may have changed. Please preview it again."
        await _save_state(db, conversation, pending_confirmation=None)
    await _save_message(db, conversation.id, "assistant", answer)
    yield sse("text_delta", {"text": answer})
    yield sse("message_end", {"conversation_id": str(conversation.id)})


async def chat_events(
    db: AsyncSession,
    user: User,
    bearer_token: str,
    message: str,
    conversation_id: UUID | None,
) -> AsyncIterator[str]:
    try:
        message = validate_message(message)
        profile = await get_profile(db, user.id)
    except (InvalidResourceData, ResourceNotFound) as error:
        yield sse("error", {"message": str(error)})
        return
    missing_conversation = False
    async with commit_or_rollback(db):
        if conversation_id is None:
            conversation = await agent_repository.create_conversation(db, user.id, message[:120])

        else:
            #Lock to avoid race conditions where multiple messages are sent at once and the state is updated incorrectly.
            conversation = await agent_repository.get_conversation(db, user.id, conversation_id, lock=True)
            if conversation is None:
                missing_conversation = True
                current_id = conversation_id
        if not missing_conversation:
            previous_constraints = (conversation.state or {}).get("constraints", {})
            #CONSTRAINTS: diet, allergens, default_budget, current msg, conversation history, current cart, etc.
            constraints = update_constraints(message, {
                "diet": profile.diet.value,
                "allergens": profile.allergens,
                "default_budget": profile.default_budget,
            }, previous_constraints)
            state = dict(conversation.state or {})
            #CONFIRMATION ka status
            if state.get("pending_action") and not (is_explicit_yes(message) or is_explicit_no(message)):
                state["pending_action"] = None
                #constraints are changing
            if state.get("pending_confirmation") and constraints != previous_constraints:
                state["pending_confirmation"] = None
            state["constraints"] = constraints
            conversation.state = state
            await agent_repository.add_message(db, conversation.id, "user", message)
            current_id = conversation.id
    if missing_conversation:
        yield sse("error", {"message": "Conversation not found"})
        return
    yield sse("message_start", {"conversation_id": str(current_id)})
    if is_explicit_yes(message) or is_explicit_no(message):
        conversation = await agent_repository.get_conversation(db, user.id, current_id)
        async for event in _direct_confirmation(db, user, conversation, bearer_token, message):
            yield event
        return

    try:
        conversation = await agent_repository.get_conversation(db, user.id, current_id)
        constraints = (conversation.state or {}).get("constraints", {})
        async with TwiggyMCPClient(bearer_token) as mcp:
            discovered = await mcp.list_tools()
            tool_map = {
                tool["name"]: tool for tool in discovered
                if tool.get("name") in {
                    "search_restaurants", "get_menu", "search_dishes", "add_to_cart", "view_cart",
                    "update_cart_item", "remove_cart_item", "preview_order", "place_order", "track_order", "cancel_order",
                }
            }
            # Re-fetch after the user message was committed so history is bounded and current.
            conversation = await agent_repository.get_conversation(db, user.id, current_id)
            system_prompt = SYSTEM_PROMPT
            if settings.AGENT_SYSTEM_PROMPT and settings.AGENT_SYSTEM_PROMPT.strip():
                system_prompt = f"{settings.AGENT_SYSTEM_PROMPT.strip()}\n\n{SYSTEM_PROMPT}"
            model_messages = [{"role": "system", "content": system_prompt}]
            model_messages.extend(build_context(profile, conversation.messages, constraints, None))

            llm = OpenAICompatibleLLM()
            schemas = {name: tool["input_schema"] for name, tool in tool_map.items()}
            llm_tools = provider_tools(discovered) #remove place order tool - can't be used directly

            #before calling agent
            calls_used = 0
            order_verified = False
            usage_total = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}


            for _ in range(settings.AGENT_MAX_TOOL_CALLS):
                completion = await llm.complete(model_messages, llm_tools)
                for key in usage_total:
                    usage_total[key] += int((completion.get("usage") or {}).get(key, 0) or 0)
                assistant = completion["message"]
                calls = assistant.get("tool_calls") or []
                if not calls:
                    answer = guard_order_claims(
                        str(assistant.get("content") or "I couldn't produce a safe response."),
                        order_verified=order_verified,
                    )
                    await _save_message(db, current_id, "assistant", answer)
                    yield sse("text_delta", {"text": answer})
                    yield sse("message_end", {"conversation_id": str(current_id), "usage": usage_total})
                    return
                model_messages.append({
                    "role": "assistant",
                    "content": assistant.get("content"),
                    "tool_calls": calls,
                })
                for call in calls:
                    calls_used += 1
                    if calls_used > settings.AGENT_MAX_TOOL_CALLS:
                        raise LLMError("Genie reached its safe tool-call limit. Please narrow the request.")
                    function = call.get("function", {})
                    name = function.get("name", "")
                    try:
                        arguments = json.loads(function.get("arguments", "{}"))
                        if not isinstance(arguments, dict):
                            raise ValueError
                    except (ValueError, TypeError):
                        arguments = None
                    if name == "cancel_order" and arguments is not None:
                        try:
                            validate_arguments(schemas[name], arguments)
                            order_id = str(UUID(arguments["id"]))
                        except (KeyError, ValueError, InvalidResourceData):
                            model_messages.append({
                                "role": "tool", "tool_call_id": call.get("id", ""),
                                "content": json.dumps({"error": "The order id was invalid."}),
                            })
                            continue
                        pending_action = {
                            "kind": "cancel_order", "order_id": order_id,
                            "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
                        }
                        await _save_state(db, conversation, pending_action=pending_action, pending_confirmation=None)
                        answer = "Please confirm: do you want me to request cancellation of this order?"
                        await _save_message(db, current_id, "assistant", answer)
                        yield sse("confirmation_required", {"kind": "cancel_order"})
                        yield sse("text_delta", {"text": answer})
                        yield sse("message_end", {"conversation_id": str(current_id)})
                        return
                    yield sse("tool_call_started", {"name": name})
                    if name not in schemas or arguments is None:
                        tool_output = {"error": "The tool name or its arguments were rejected."}
                        trace_summary = "The tool request was rejected."
                        yield sse("tool_call_completed", {"name": name, "error": trace_summary})
                    elif name == "place_order":
                        tool_output = {"error": "Order placement requires explicit user confirmation."}
                        trace_summary = "Order placement requires confirmation."
                        yield sse("tool_call_completed", {"name": name, "error": trace_summary})
                    else:
                        try:
                            safe_output, raw_output = await execute_tool(
                                db, user.id, mcp, name, arguments, schemas[name], constraints
                            )
                            tool_output = safe_output
                            if isinstance(tool_output, dict) and "error" in tool_output:
                                trace_summary = "The tool could not complete the request."
                                yield sse("tool_call_completed", {"name": name, "error": trace_summary})
                            else:
                                if name == "track_order":
                                    order_verified = True
                                if name == "preview_order":
                                    # Keep the confirmation id only in trusted user-owned DB state.
                                    preview = _as_dict(raw_output)
                                    confirmation_id = preview.get("confirmation_id")
                                    if confirmation_id:
                                        pending_preview = {
                                            "confirmation_id": confirmation_id,
                                            "expires_at": str(preview.get("expires_at", "")),
                                            "total": float(preview.get("total", 0)),
                                            "requires_extra_approval": bool(preview.get("requires_extra_approval")),
                                            "extra_approval_ready": False,
                                        }
                                        await _save_state(db, conversation, pending_confirmation=pending_preview, pending_action=None)
                                        yield sse("confirmation_required", {
                                            "total": pending_preview["total"],
                                            "requires_extra_approval": pending_preview["requires_extra_approval"],
                                            "expires_at": pending_preview["expires_at"],
                                        })
                                if name in {"add_to_cart", "update_cart_item", "remove_cart_item"}:
                                    await _save_state(db, conversation, pending_confirmation=None)
                                    # The UI refreshes its authenticated cart directly. A separate MCP
                                    # refresh here must not turn a successful mutation into a failure.
                                    yield sse("cart_updated", {"updated": True})
                                trace_summary = _tool_trace_summary(name, tool_output)
                                yield sse("tool_call_completed", {"name": name, "summary": trace_summary})
                        except Exception as error:
                            logger.info("Genie tool call failed: %s", type(error).__name__)
                            tool_output = {"error": "The requested commerce action failed validation or is temporarily unavailable."}
                            trace_summary = "The request could not be completed."
                            yield sse("tool_call_completed", {"name": name, "error": tool_output["error"]})
                    model_messages.append({
                        "role": "tool",
                        "tool_call_id": call.get("id", ""),
                        "content": json.dumps(tool_output, ensure_ascii=False, default=str),
                    })
                    await _save_message(
                        db, current_id, "tool",
                        json.dumps({"summary": trace_summary}, ensure_ascii=False),
                        {"name": name},
                    )
            answer = "I stopped after several dependent tool steps. Please make the next choice explicit."
            await _save_message(db, current_id, "assistant", answer)
            yield sse("text_delta", {"text": answer})
            yield sse("message_end", {"conversation_id": str(current_id)})
    except LLMError as error:
        yield sse("error", {"message": str(error), "conversation_id": str(current_id)})
        yield sse("message_end", {"conversation_id": str(current_id)})
    except Exception as error:
        logger.exception("Genie request failed (%s)", type(error).__name__)
        yield sse("error", {"message": "Genie is temporarily unavailable. Please try again.", "conversation_id": str(current_id)})
        yield sse("message_end", {"conversation_id": str(current_id)})
