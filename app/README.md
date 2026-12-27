# Twiggy Genie API

## Run locally

Requirements: Python 3.13 or newer and [uv](https://docs.astral.sh/uv/).

From PowerShell, install the project dependencies:

```powershell
cd "C:\Users\HP\Desktop\Projects\AI\Twiggy-Genie\app"
uv sync
```

Create an `.env` file in this directory with your database and Supabase settings:

```env
DB_URL=postgresql+asyncpg://<user>:<password>@<host>:<port>/<database>
SUPABASE_URL=https://<your-project>.supabase.co
SUPABASE_KEY=<your-key>
```

Apply database migrations, then start the development server:

```powershell
uv run alembic upgrade head
uv run uvicorn main:app --reload
```

The API is available at <http://127.0.0.1:8000>. Interactive API documentation is at <http://127.0.0.1:8000/docs>. The `/ready` endpoint checks that the database is connected.

## Genie agent

The agent uses the authenticated remote MCP server and Gemini's OpenAI-compatible API. Existing `GEMINI_API_KEY`, `LLM_MODEL`, `LLM_TEMPERATURE`, and `SYSTEM_PROMPT` variables are supported; the `AGENT_*` aliases below are also accepted:

```env
AGENT_MCP_SERVER_URL=http://127.0.0.1:8001/mcp
AGENT_LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai
AGENT_LLM_API_KEY=<server-side-gemini-api-key>
AGENT_LLM_MODEL=<your-gemini-model>
AGENT_LLM_TEMPERATURE=0.2
AGENT_SYSTEM_PROMPT=<optional-deployment-guidance>
AGENT_LLM_TIMEOUT_SECONDS=30
AGENT_MAX_TOOL_CALLS=6
```

Start the MCP server from the `mcp` directory in a separate terminal using its existing setup instructions and configure its Commerce API URL to `http://127.0.0.1:8000`. Run the migration before starting the API; it creates user-owned conversation and message tables.

`POST /api/agent/chat` accepts `{"message":"...","conversation_id":null}` with a user bearer token and responds with Server-Sent Events. Events include `message_start`, tool call start/completion, `cart_updated`, `confirmation_required`, `text_delta`, `order_placed`, `error`, and `message_end`. Reuse the returned conversation ID for the next turn. Conversation list, detail, and delete endpoints are under `/api/agent/conversations` and are scoped to the authenticated user.

The model cannot call `place_order` directly. Genie stores the Commerce API preview confirmation in the owning conversation and calls placement only after a clear user confirmation. Orders above Rs 2,000 require a second confirmation. Diet, allergens, budget, restaurant-open state, confirmation ownership, and confirmation expiry are also checked in backend code.

### Evaluation

Get a fresh user token from `POST /api/eval/token` with a profile JSON body, then run the supplied 25-intent sample against a running API and MCP server:

```powershell
cd "C:\Users\HP\Desktop\Projects\AI\Twiggy-Genie\app"
$env:EVAL_API_URL = "http://127.0.0.1:8000"
uv run python scripts/evaluate_agent.py
```

Set `EVAL_INTENT_LIMIT=40` to run all supplied intents. The runner prints per-intent results plus task success rate, constraint violations, average tool calls, latency, token counts, and estimated cost when both token price settings are configured. No benchmark results are recorded here because the agent has not yet been evaluated against a live model, database, and MCP server.
