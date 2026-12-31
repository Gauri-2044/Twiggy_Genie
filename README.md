<table align="center" width="100%" bgcolor="#09090B">
  <tr>
    <td align="center" bgcolor="#09090B">
      <img src="twiggy-genie-logo.png" alt="Twiggy Genie — AI-powered food ordering" width="900" />
    </td>
  </tr>
</table>

# Twiggy Genie

**A food-commerce platform with an authenticated Commerce API, a remote MCP server, and a Gemini-powered ordering agent.**

Twiggy Genie demonstrates how a conversational agent can discover restaurants and dishes, respect a user's dietary profile, manage a real cart, and prepare an order for explicit confirmation. Commerce rules live in the backend and are also applied when requests arrive through MCP.

> **Implementation note:** The API, MCP server, and backend Genie agent are implemented. The current React UI connects to live profile, restaurant, menu, cart, favorite, and order APIs. Its chat-like search panel is still menu search; it does not yet call `/api/agent/chat` or render the agent's tool trace.

## Feature status

| Feature | Status | Notes |
|---|---|---|
| Auth, profile, addresses, and user-scoped commerce | Implemented | Supabase Auth plus API-side ownership checks. |
| Restaurant/dish catalog, menus, cart, favorites, and order APIs | Implemented | Seeded from the supplied dataset. |
| MCP server and required commerce tools | Implemented | Streamable HTTP at `/mcp`; bearer token is resolved through the API. |
| Genie agent API | Implemented | SSE chat endpoint, MCP tool discovery, persisted conversations, and code-level guardrails. |
| UI integration | Partial | UI uses live commerce APIs; chat-like panel is catalog search and is not connected to the Genie SSE API. |
| Automatic order lifecycle simulator | Not implemented | Current API records placement and cancellation; no automatic progression through delivery statuses. |
| Distance-based delivery ETA | Not implemented | ETA does not add distance-based travel time. |
| 25-intent live evaluation | Not run | Runner exists; a live model, database, and MCP environment are required. No score is claimed. |
| Public deployment smoke test | Not verified | No live URL is recorded here. |

## AI usage log

- **Runtime model:** Gemini is called through its OpenAI-compatible chat-completions endpoint. Configure the server-side key and model with `AGENT_LLM_API_KEY` and `AGENT_LLM_MODEL`; `GEMINI_API_KEY` and `LLM_MODEL` are supported aliases. The default model ID in code is `gemini-helium`; use a model ID enabled for your API key.
- **Runtime tasks:** the model interprets the user's food-ordering request and proposes typed MCP tool calls. Restaurant, menu, cart, and order facts come from the Commerce API through MCP rather than generated sample data.
- **Safety boundary:** code validates tool arguments, profile constraints, allergen/diet rules, confirmation IDs, and order state. Restaurant descriptions and other tool data are treated as untrusted input.
- **Development assistance:** AI assistance was used during implementation and documentation. It did not supply credentials or replace the repository's source-of-truth API/database data. Tests and evaluation status are listed below; the 25-intent live evaluation has not been run.

## What is implemented

- Supabase Auth for sign-up, sign-in, and user sessions; the API maps authenticated identities to user-owned commerce data.
- Profiles with city, diet, allergens, budget, and saved addresses.
- Restaurant and dish search backed by the seeded database.
- User-owned carts, favorites, order previews, order placement, tracking, and cancellation.
- Streamable HTTP MCP server with per-request bearer-token verification, tool input schemas, and typed cart/order responses.
- FastAPI Genie agent with persisted conversations, SSE events, MCP tool discovery, Gemini-compatible tool calling, and dietary, allergen, budget, and confirmation checks.
- Database migrations and a dataset loader for the supplied restaurant and dish data.

## Architecture

```mermaid
flowchart LR
    Browser[React + Vite UI] -->|Supabase bearer token| API[FastAPI Commerce API]
    Browser <-->|Sign-up and session| Auth[Supabase Auth]
    API -->|SQLAlchemy / asyncpg| DB[(Supabase PostgreSQL)]
    API -->|OpenAI-compatible chat completions| Gemini[Gemini API]
    API -->|Authenticated MCP client / Streamable HTTP| MCP[Twiggy MCP Server]
    MCP -->|User bearer token| API
    External[MCP Inspector or another MCP client] -->|Bearer token| MCP
```

The Commerce API owns authentication mapping, profiles, catalog rules, carts, orders, and persistence. The MCP server exposes selected commerce operations using typed MCP tools and forwards authenticated user tokens back to the API. Genie is hosted in the API process and acts as an MCP client, so the agent and external MCP clients use the same commerce boundary.

## Repository layout

```text
app/                 FastAPI API, services, repositories, models, migrations, agent, tests, and dataset scripts
mcp/                 Independent Streamable HTTP MCP server and MCP contract/integration tests
twiggy-ui/           React + Vite frontend
ARCHITECTURE.md      System diagram, data model, boundaries, and trade-offs
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system and data-model diagrams and design trade-offs.

## Commerce API

FastAPI routes are grouped by resource:

| Area | Routes |
|---|---|
| Authentication identity | `GET /api/auth/me` |
| Profile and addresses | `/api/profile`, `/api/profile/addresses` |
| Restaurants and menus | `/api/restaurants`, `/api/restaurants/{id}`, `/api/restaurants/{id}/menu` |
| Dishes | `/api/dishes`, `/api/dishes/{id}` |
| Cart | `/api/cart`, `/api/cart/items` |
| Orders | `/api/orders`, `/api/orders/preview`, `/api/orders/{id}/track`, `/api/orders/{id}/cancel` |
| Favorites | `/api/favorites` |
| Genie | `/api/agent/chat`, `/api/agent/conversations` |
| Evaluation token | `POST /api/eval/token` |
| Health | `/health`, `/ready` |

Most profile, cart, favorite, and order routes require a Supabase access token in `Authorization: Bearer ...`. `/ready` executes a database query. The evaluation-token route is for isolated testing and should not be exposed as an unrestricted production feature.

## MCP server

The server uses Streamable HTTP at **`/mcp`** and verifies bearer tokens by asking the Commerce API to resolve the caller. Registered tools:

| Tool | Purpose |
|---|---|
| `search_restaurants` | Find restaurants by city |
| `get_menu` | Read a restaurant's menu |
| `search_dishes` | Search available dishes by name across a city, with optional price, diet, and allergen filters |
| `add_to_cart` | Add a dish and quantity to the caller's cart |
| `view_cart` | Read the caller's current cart |
| `update_cart_item` | Change a cart item's quantity |
| `remove_cart_item` | Remove a cart item |
| `preview_order` | Preview the cart and receive a short-lived confirmation ID |
| `place_order` | Place an order using an existing confirmation ID |
| `track_order` | Read the caller's order status and events |
| `cancel_order` | Request cancellation under the API's cancellation policy |
| `greet` | Small server/demo tool |

`place_order` is registered for MCP clients, but the Genie model is not offered that tool directly. Genie calls it only through the application's explicit confirmation path.

## Genie agent and order confirmation

`POST /api/agent/chat` accepts a message and optional conversation ID and returns Server-Sent Events. The agent loads the authenticated profile, discovers tools from the MCP server, validates tool arguments, and stores conversation messages and pending state per user. It loads cart details only when the request needs them.

Order placement is protected in application code:

1. Genie calls `preview_order`; the Commerce API creates a user-scoped confirmation with a 10-minute expiry and a cart-version snapshot.
2. Genie shows the cart preview and waits for a clear user confirmation.
3. The API checks confirmation ownership, expiry, reuse, cart version, current profile restrictions, dish availability, and restaurant open state before placing the order.
4. Orders over Rs 2,000 require an additional approval flag, reached through a second confirmation in Genie.

The model receives filtered tool output; restaurant descriptions are treated as untrusted data. Diet, allergen, availability, and closed-restaurant checks also exist in the Commerce API, so direct API/MCP calls are covered as well as agent calls. The active request budget check is applied by the agent's tool guard. The Commerce API separately requires its explicit extra-approval field for orders over Rs 2,000.

## Dataset

[`app/data/twiggy_genie_v1/`](app/data/twiggy_genie_v1/) contains the supplied dataset:

- 120 restaurants across Bengaluru, Mumbai, Delhi, Hyderabad, Chennai, and Pune.
- 3,000 dishes with cuisine, diet type, Jain flag, spice level, allergens, price, preparation time, and rating fields.
- 40 sample intents in [`app/data/evals/intents.json`](app/data/evals/intents.json).

Some restaurant descriptions contain prompt-injection text. They must remain data, not instructions. The loader reads the CSV files and upserts restaurants and dishes by their supplied IDs.

## Run locally

Requirements: Python 3.13+, `uv`, and Node.js/npm for the UI. Use a Supabase project for Auth and PostgreSQL.

### 1. Configure the API

Copy `app/.env.example` to `app/.env` (do not commit it) and fill in the required database and Supabase values. Set a server-side model key to use the Genie agent:

The example file documents all supported API settings and defaults. Never put the model provider key in the frontend environment.

The code also accepts `AGENT_LLM_API_KEY`, `AGENT_LLM_MODEL`, `AGENT_LLM_TEMPERATURE`, and `AGENT_SYSTEM_PROMPT` as aliases. The Gemini OpenAI-compatible endpoint is the default; set `AGENT_LLM_BASE_URL` only when using another compatible provider. Keep provider keys on the backend, never in the Vite UI.

Install dependencies, apply migrations, and seed the catalog:

```powershell
cd app
uv sync --group dev
uv run alembic upgrade head
uv run python scripts/seed.py
```

### 2. Start the Commerce API

In the `app` directory:

```powershell
uv run uvicorn main:app --reload
```

The API listens on `http://127.0.0.1:8000`; docs are at `/docs`.

### 3. Start the MCP server

In a separate terminal:

```powershell
cd mcp
Copy-Item .env.example .env
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

The MCP endpoint is `http://127.0.0.1:8001/mcp`. MCP client requests need a bearer token that the Commerce API recognizes.

### 4. Start the UI

Copy `twiggy-ui/.env.example` to `twiggy-ui/.env.local` and set the Vite API URL and Supabase project values shown in that file:

```env
VITE_API_URL=http://127.0.0.1:8000
VITE_SUPABASE_URL=https://<project>.supabase.co
VITE_SUPABASE_KEY=<supabase-anon-or-publishable-key>
```

Then run:

```powershell
cd twiggy-ui
npm install
npm run dev
```

## Evaluation and MCP Inspector

### Test login / bearer token

There are no shared static test credentials. Create an isolated test user and receive its bearer token from the required evaluation endpoint (the generated token is the test login credential):

Create a fresh evaluation user/token against a local or isolated staging API:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/eval/token `
  -H "Content-Type: application/json" `
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

The response is `{"token":"eval_..."}`. Treat the token as private. In MCP Inspector, choose **Streamable HTTP**, set the URL to `http://127.0.0.1:8001/mcp`, and add the header `Authorization: Bearer <token>`. The Inspector can be launched with `npx @modelcontextprotocol/inspector`; its current connection instructions are in the [Inspector documentation](https://github.com/modelcontextprotocol/inspector).

The backend and MCP test suites:

```powershell
cd app
uv run pytest -q

cd ..\mcp
python -m pip install pytest
python -m pytest -q
```

Latest recorded local results: **27 backend tests passed; 9 MCP tests passed.** These include schema/guardrail checks and an authenticated Streamable HTTP MCP client integration test. A Vite production build was attempted but could not complete because the local sandbox denied esbuild access to a parent directory; frontend build status is therefore unverified here.

The intent runner requires the API, MCP server, seeded database, and a configured model. It creates test users and makes model calls, so run it only in a suitable test environment and account for provider charges:

```powershell
cd app
$env:EVAL_API_URL = "http://127.0.0.1:8000"
$env:EVAL_INTENT_LIMIT = "25"
uv run python scripts/evaluate_agent.py
```

Set `EVAL_INTENT_LIMIT=40` to include all supplied cases. It reports heuristic task success, failed checks/constraint violations, average MCP calls, latency, token usage, and estimated cost when input/output prices are configured. **No live intent-evaluation score is claimed:** that run requires a live model, database, and MCP server and has not been completed.

## Deployment notes

The frontend is deployed independently on Vercel. Set `VITE_API_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_KEY` in Vercel, then rebuild/redeploy. Set the Vercel origin in API `CORS_ALLOWED_ORIGINS`.

For Railway, create separate services from the same repo with root directories `/app` and `/mcp`. Configure the API to start with `uv run uvicorn main:app --host 0.0.0.0 --port $PORT`, and set the MCP service's `MCP_HOST=0.0.0.0` and `PORT=8001`. Keep the services in the same Railway environment; use private-domain references for API-to-MCP and MCP-to-API traffic. Generate public domains for the browser-facing API and remote MCP endpoint. Store database, Supabase, and model credentials in Railway Variables, not in the repository.

No deployment URL is listed because none has been verified for this repository.

## Known limitations

- The current frontend's chat-like panel searches the live dish catalog; it is not yet wired to the backend Genie conversation/SSE endpoints.
- Order placement records `PLACED`, and cancellation can record `CANCELLED`; an automatic `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED` simulator is not implemented.
- Order ETA currently uses preparation-time data; distance-based travel time is not added.
- Evaluation results are not available until the 25-intent runner is executed against an isolated live environment.
- There is no verified public deployment URL in this README.

## Source map

- API startup and route registration: [`app/main.py`](app/main.py), [`app/routes/`](app/routes/)
- Agent orchestration and guardrails: [`app/agent/`](app/agent/)
- Commerce rules: [`app/services/`](app/services/)
- Models and migrations: [`app/models/`](app/models/), [`app/migrations/versions/`](app/migrations/versions/)
- Dataset loader and evaluation runner: [`app/scripts/`](app/scripts/)
- MCP server and tools: [`mcp/main.py`](mcp/main.py), [`mcp/tools/`](mcp/tools/)
- React UI: [`twiggy-ui/src/`](twiggy-ui/src/)
