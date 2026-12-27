# Twiggy Genie Architecture

## System diagram

```mermaid
flowchart LR
    User[Browser user] --> UI[React + Vite web app]
    UI -->|Supabase session and bearer token| Auth[Supabase Auth]
    UI -->|Commerce REST API| API[FastAPI Commerce API]
    API --> DB[(Supabase PostgreSQL)]
    API -->|Gemini OpenAI-compatible API| LLM[Gemini model]
    API -->|Authenticated Streamable HTTP MCP client| MCP[Twiggy MCP server]
    MCP -->|Commerce API + forwarded user token| API
    Client[External MCP client] -->|Bearer token, Streamable HTTP| MCP
```

The browser uses Supabase Auth for normal sign-up and sign-in, then sends its access token to the Commerce API. The API resolves the identity and scopes profile, cart, favorite, and order operations to that user. The MCP server is a separate HTTP service; each request carries a user bearer token that it forwards to the Commerce API. Genie runs in the API process, discovers the MCP tools, and uses the same authenticated commerce boundary. The model proposes tool calls, while API and agent code enforce the applicable restrictions.

## Data model

```mermaid
erDiagram
    USERS ||--|| PROFILES : has
    USERS ||--o{ ADDRESSES : saves
    USERS ||--o| CARTS : owns
    CARTS ||--o{ CART_ITEMS : contains
    RESTAURANTS ||--o{ DISHES : offers
    RESTAURANTS ||--o{ CARTS : selected_for
    USERS ||--o{ ORDERS : places
    RESTAURANTS ||--o{ ORDERS : fulfills
    ORDERS ||--|{ ORDER_ITEMS : snapshots
    ORDERS ||--o{ ORDER_EVENTS : records
    USERS ||--o{ CONFIRMATIONS : previews
    CARTS ||--o{ CONFIRMATIONS : snapshots
    CONFIRMATIONS ||--o| ORDERS : authorizes
    USERS ||--o{ FAVORITES : saves
    DISHES ||--o{ FAVORITES : is_saved
    USERS ||--o{ AGENT_CONVERSATIONS : has
    AGENT_CONVERSATIONS ||--o{ AGENT_MESSAGES : contains
```

- **Identity and preferences:** `users` maps an application user to a Supabase identity. `profiles` stores city, diet, allergens, and default budget; `addresses` stores user-owned delivery addresses.
- **Catalog:** `restaurants` contain city, cuisine, hours, rating, and open state. `dishes` belong to a restaurant and carry diet type, Jain flag, spice, allergens, price, prep time, rating, and availability.
- **Commerce:** each user has a cart with cart items. Orders retain item-name and price snapshots, status, ETA, and an event history. A confirmation is user-scoped, expires, and snapshots the cart version before placement.
- **Personal and conversation state:** favorites belong to a user and dish. Agent conversations belong to a user and contain ordered messages plus conversation state.
- **Evaluation auth:** `api_tokens` stores hashed evaluation tokens, expiry, and revocation state; raw tokens are returned only at creation.

Foreign keys, uniqueness rules, and checks enforce key relationships and valid quantities/statuses. Diet, allergen, open-restaurant, ownership, budget, and confirmation checks also run in application code because they depend on a caller's profile and current request state.

## Order confirmation boundary

`preview_order` creates a random, user-scoped confirmation that expires after ten minutes and records the cart version and checkout snapshot. `place_order` requires that confirmation and validates its owner, expiry, use state, cart version, current profile restrictions, item availability, and restaurant state. This makes confirmation an API-enforced state transition, not a model instruction. Orders over ₹2,000 require an additional approval flag.

## Trade-offs

- **Supabase Auth and PostgreSQL:** using managed identity and relational storage keeps user isolation and transactional cart/order updates straightforward. It ties deployment configuration to Supabase and PostgreSQL-compatible infrastructure.
- **Separate MCP service:** this keeps the MCP protocol boundary independently usable by external clients and independently deployable. It adds a network hop and requires careful bearer-token forwarding and service URL configuration.
- **MCP as the agent's commerce interface:** Genie and external MCP clients share tool contracts, reducing duplicate business paths. Tool schemas are a second interface to maintain alongside REST routes.
- **Gemini through an OpenAI-compatible adapter:** this keeps tool calling behind a small provider-neutral HTTP interface and allows a model ID to be configured. Provider-specific behavior and tool-call compatibility still need evaluation against the selected model.
- **Application-level confirmation and safety checks:** these checks use current user and database state and can reject unsafe calls even when the model or an MCP client requests them. They require focused tests as policies evolve.
- **Current scope limits:** the browser chat panel is catalog search rather than the SSE agent; automatic order-status progression and distance-based travel ETA are not implemented. Those gaps are listed in the README feature status.

## Runtime boundaries and configuration

The Commerce API owns the domain and persistence. MCP tools validate their input and call API routes rather than accessing the database directly. The model receives tool results as untrusted data; restaurant descriptions are not treated as instructions. API and MCP configuration examples are in [`app/.env.example`](app/.env.example) and [`mcp/.env.example`](mcp/.env.example); frontend configuration is in [`twiggy-ui/.env.example`](twiggy-ui/.env.example).
