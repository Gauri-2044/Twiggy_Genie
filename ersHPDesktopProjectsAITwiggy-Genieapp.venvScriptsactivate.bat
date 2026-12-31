warning: in the working copy of 'app/.env.example', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/agent/llm.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/agent/mcp_client.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/agent/orchestrator.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/agent/streaming.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'mcp/.env', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'twiggy-ui/src/services/api.service.ts', LF will be replaced by CRLF the next time Git touches it
[1mdiff --git a/app/.env.example b/app/.env.example[m
[1mindex 8dbd38c..094e649 100644[m
[1m--- a/app/.env.example[m
[1m+++ b/app/.env.example[m
[36m@@ -13,7 +13,7 @@[m [mSUPABASE_KEY=your-supabase-anon-or-publishable-key[m
 # AGENT_LLM_API_KEY and AGENT_LLM_MODEL names shown here.[m
 AGENT_LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai[m
 AGENT_LLM_API_KEY=your-server-side-model-api-key[m
[31m-AGENT_LLM_MODEL=gemini-helium[m
[32m+[m[32mAGENT_LLM_MODEL=gemini-3.5-flash-lite[m
 AGENT_LLM_TEMPERATURE=0.2[m
 # Optional operator guidance; leave blank to use the built-in system prompt.[m
 AGENT_SYSTEM_PROMPT=[m
[1mdiff --git a/app/agent/llm.py b/app/agent/llm.py[m
[1mindex ebfda85..3be6bd8 100644[m
[1m--- a/app/agent/llm.py[m
[1m+++ b/app/agent/llm.py[m
[36m@@ -1,9 +1,12 @@[m
 from typing import Any[m
[32m+[m[32mimport logging[m
 [m
 import httpx[m
 [m
 from config import settings[m
 [m
[32m+[m[32mlogger = logging.getLogger(__name__)[m
[32m+[m
 [m
 class LLMError(RuntimeError):[m
     pass[m
[36m@@ -24,7 +27,7 @@[m [mclass OpenAICompatibleLLM:[m
         }[m
         if tools:[m
             body["tools"] = tools[m
[31m-            body["tool_choice"] = "auto"[m
[32m+[m[32m            body["tool_choice"] = "auto" #LLM select tools automatically, or "none" to disable tool-calling[m
         try:[m
             async with httpx.AsyncClient(timeout=settings.AGENT_LLM_TIMEOUT_SECONDS) as client:[m
                 response = await client.post([m
[36m@@ -38,13 +41,21 @@[m [mclass OpenAICompatibleLLM:[m
             raise LLMError("The agent model timed out. Please try again.") from None[m
         except httpx.HTTPStatusError as error:[m
             status = error.response.status_code[m
[32m+[m[32m            logger.warning("Gemini chat completion returned HTTP %s for model %s", status, settings.AGENT_LLM_MODEL)[m
             if status == 429:[m
                 raise LLMError("The agent model is busy. Please try again shortly.") from None[m
[32m+[m[32m            if status in {401, 403}:[m
[32m+[m[32m                raise LLMError("The agent model rejected its API credentials. Check the backend model API key.") from None[m
[32m+[m[32m            if status == 404:[m
[32m+[m[32m                raise LLMError(f"The configured agent model '{settings.AGENT_LLM_MODEL}' was not found. Check LLM_MODEL on the backend.") from None[m
[32m+[m[32m            if status == 400:[m
[32m+[m[32m                raise LLMError("The agent model rejected this request. Check its model setting and tool-call configuration.") from None[m
             raise LLMError("The agent model could not complete this request.") from None[m
         except (httpx.HTTPError, ValueError):[m
             raise LLMError("The agent model is unavailable or returned invalid data.") from None[m
         try:[m
             message = payload["choices"][0]["message"][m
[32m+[m[32m            #check the type of message[m
             if not isinstance(message, dict):[m
                 raise TypeError[m
             return {"message": message, "usage": payload.get("usage", {})}[m
[1mdiff --git a/app/agent/mcp_client.py b/app/agent/mcp_client.py[m
[1mindex 36307d5..9c24db7 100644[m
[1m--- a/app/agent/mcp_client.py[m
[1m+++ b/app/agent/mcp_client.py[m
[36m@@ -26,7 +26,10 @@[m [mclass TwiggyMCPClient:[m
         self.client = Client([m
             settings.AGENT_MCP_SERVER_URL,[m
             auth=BearerAuth(self.bearer_token),[m
[31m-            read_timeout_seconds=15,[m
[32m+[m[32m            # The MCP session stays open while the LLM is thinking. Keep its[m
[32m+[m[32m            # read timeout above the provider timeout or the idle SSE stream[m
[32m+[m[32m            # can expire before the agent makes its next tool call.[m
[32m+[m[32m            read_timeout_seconds=max(60, settings.AGENT_LLM_TIMEOUT_SECONDS + 30),[m
         )[m
         await self.client.__aenter__()[m
         return self[m
[1mdiff --git a/app/agent/orchestrator.py b/app/agent/orchestrator.py[m
[1mindex 8f089cd..f67baa7 100644[m
[1m--- a/app/agent/orchestrator.py[m
[1m+++ b/app/agent/orchestrator.py[m
[36m@@ -156,21 +156,26 @@[m [masync def chat_events([m
     async with commit_or_rollback(db):[m
         if conversation_id is None:[m
             conversation = await agent_repository.create_conversation(db, user.id, message[:120])[m
[32m+[m
         else:[m
[32m+[m[32m            #Lock to avoid race conditions where multiple messages are sent at once and the state is updated incorrectly.[m
             conversation = await agent_repository.get_conversation(db, user.id, conversation_id, lock=True)[m
             if conversation is None:[m
                 missing_conversation = True[m
                 current_id = conversation_id[m
         if not missing_conversation:[m
             previous_constraints = (conversation.state or {}).get("constraints", {})[m
[32m+[m[32m            #CONSTRAINTS: diet, allergens, default_budget, current msg, conversation history, current cart, etc.[m
             constraints = update_constraints(message, {[m
                 "diet": profile.diet.value,[m
                 "allergens": profile.allergens,[m
                 "default_budget": profile.default_budget,[m
             }, previous_constraints)[m
             state = dict(conversation.state or {})[m
[32m+[m[32m            #CONFIRMATION ka status[m
             if state.get("pending_action") and not (is_explicit_yes(message) or is_explicit_no(message)):[m
                 state["pending_action"] = None[m
[32m+[m[32m                #constraints are changing[m
             if state.get("pending_confirmation") and constraints != previous_constraints:[m
                 state["pending_confirmation"] = None[m
             state["constraints"] = constraints[m
[36m@@ -214,12 +219,17 @@[m [masync def chat_events([m
                 system_prompt = f"{settings.AGENT_SYSTEM_PROMPT.strip()}\n\n{SYSTEM_PROMPT}"[m
             model_messages = [{"role": "system", "content": system_prompt}][m
             model_messages.extend(build_context(profile, conversation.messages, constraints, cart))[m
[32m+[m
             llm = OpenAICompatibleLLM()[m
             schemas = {name: tool["input_schema"] for name, tool in tool_map.items()}[m
[31m-            llm_tools = provider_tools(discovered)[m
[32m+[m[32m            llm_tools = provider_tools(discovered) #remove place order tool - can't be used directly[m
[32m+[m
[32m+[m[32m            #before calling agent[m
             calls_used = 0[m
             order_verified = False[m
             usage_total = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}[m
[32m+[m
[32m+[m
             for _ in range(4):[m
                 completion = await llm.complete(model_messages, llm_tools)[m
                 for key in usage_total:[m
[1mdiff --git a/app/agent/streaming.py b/app/agent/streaming.py[m
[1mindex f276c90..b90d9c6 100644[m
[1m--- a/app/agent/streaming.py[m
[1m+++ b/app/agent/streaming.py[m
[36m@@ -1,7 +1,7 @@[m
 import json[m
 from typing import Any[m
 [m
[31m-[m
[32m+[m[32m#server-sent events (SSE) format[m
 def sse(event: str, data: dict[str, Any]) -> str:[m
     encoded = json.dumps(data, ensure_ascii=False, separators=(",", ":"))[m
     return f"event: {event}\ndata: {encoded}\n\n"[m
[1mdiff --git a/app/config.py b/app/config.py[m
[1mindex 75d511c..bc82ab8 100644[m
[1m--- a/app/config.py[m
[1m+++ b/app/config.py[m
[36m@@ -19,7 +19,7 @@[m [mclass Settings(BaseSettings):[m
         validation_alias=AliasChoices("AGENT_LLM_API_KEY", "GEMINI_API_KEY"),[m
     )[m
     AGENT_LLM_MODEL: str = Field([m
[31m-        default="gemini-helium",[m
[32m+[m[32m        default="gemini-3.5-flash-lite",[m
         validation_alias=AliasChoices("AGENT_LLM_MODEL", "LLM_MODEL"),[m
     )[m
     AGENT_LLM_TEMPERATURE: float = Field([m
[1mdiff --git a/mcp/.env b/mcp/.env[m
[1mindex aff2b19..c4fc133 100644[m
[1m--- a/mcp/.env[m
[1m+++ b/mcp/.env[m
[36m@@ -1,5 +1,5 @@[m
[31m-COMMERCE_API_URL=https://tranquil-love-production-a8aca8b2.up.railway.app[m
[32m+[m[32mCOMMERCE_API_URL=http://127.0.0.1:8000[m
 HTTP_TIMEOUT_SECONDS=10[m
 MCP_HOST=0.0.0.0[m
[31m-MCP_AUTH_ISSUER_URL=https://tranquil-love-production-a8aca8b2.up.railway.app[m
[31m-MCP_RESOURCE_URL=https://tranquil-love-production-a8aca8b2.up.railway.app/mcp[m
\ No newline at end of file[m
[32m+[m[32mMCP_AUTH_ISSUER_URL=http://127.0.0.1:8000[m
[32m+[m[32mMCP_RESOURCE_URL=http://127.0.0.1:8001/mcp[m
\ No newline at end of file[m
[1mdiff --git a/twiggy-ui/src/services/api.service.ts b/twiggy-ui/src/services/api.service.ts[m
[1mindex f97bf8f..1c6c7e1 100644[m
[1m--- a/twiggy-ui/src/services/api.service.ts[m
[1m+++ b/twiggy-ui/src/services/api.service.ts[m
[36m@@ -2,7 +2,12 @@[m [mimport { supabase } from "../lib/supabase";[m
 [m
 const apiUrl = import.meta.env.VITE_API_URL?.replace(/\/$/, "");[m
 [m
[31m-const numericMoneyFields = new Set(["price", "total", "unit_price", "default_budget"]);[m
[32m+[m[32mconst numericMoneyFields = new Set([[m
[32m+[m[32m  "price",[m
[32m+[m[32m  "total",[m
[32m+[m[32m  "unit_price",[m
[32m+[m[32m  "default_budget",[m
[32m+[m[32m]);[m
 [m
 function normalizeApiNumbers(value: unknown): unknown {[m
   if (Array.isArray(value)) return value.map(normalizeApiNumbers);[m
[36m@@ -41,7 +46,15 @@[m [mexport type Dish = {[m
   rating: number;[m
   is_available: boolean;[m
 };[m
[31m-export type Restaurant = { id: string; name: string; city: string; cuisine: string; rating: number; is_open: boolean; price_band: number };[m
[32m+[m[32mexport type Restaurant = {[m
[32m+[m[32m  id: string;[m
[32m+[m[32m  name: string;[m
[32m+[m[32m  city: string;[m
[32m+[m[32m  cuisine: string;[m
[32m+[m[32m  rating: number;[m
[32m+[m[32m  is_open: boolean;[m
[32m+[m[32m  price_band: number;[m
[32m+[m[32m};[m
 export type RestaurantDetail = Restaurant & {[m
   description: string;[m
   lat: number;[m
[36m@@ -50,16 +63,34 @@[m [mexport type RestaurantDetail = Restaurant & {[m
   closing_time: string;[m
 };[m
 export type CartItem = { id: string; quantity: number; dish: Dish };[m
[31m-export type Cart = { id: string; restaurant_id: string | null; items: CartItem[]; total: number };[m
[32m+[m[32mexport type Cart = {[m
[32m+[m[32m  id: string;[m
[32m+[m[32m  restaurant_id: string | null;[m
[32m+[m[32m  items: CartItem[];[m
[32m+[m[32m  total: number;[m
[32m+[m[32m};[m
 export type Favorite = { id: string; dish: Dish; created_at: string };[m
[31m-export type Address = { id: string; label: string; address_line: string; city: string; state: string; postal_code: string; is_default: boolean };[m
[32m+[m[32mexport type Address = {[m
[32m+[m[32m  id: string;[m
[32m+[m[32m  label: string;[m
[32m+[m[32m  address_line: string;[m
[32m+[m[32m  city: string;[m
[32m+[m[32m  state: string;[m
[32m+[m[32m  postal_code: string;[m
[32m+[m[32m  is_default: boolean;[m
[32m+[m[32m};[m
 export type Order = {[m
   id: string;[m
   status: string;[m
   total: number;[m
   eta_minutes: number;[m
   created_at: string;[m
[31m-  items: { dish_id: string; dish_name: string; unit_price: number; quantity: number }[];[m
[32m+[m[32m  items: {[m
[32m+[m[32m    dish_id: string;[m
[32m+[m[32m    dish_name: string;[m
[32m+[m[32m    unit_price: number;[m
[32m+[m[32m    quantity: number;[m
[32m+[m[32m  }[];[m
 };[m
 export type OrderPreview = {[m
   confirmation_id: string;[m
[36m@@ -71,16 +102,27 @@[m [mexport type OrderPreview = {[m
 export type AgentStreamEvent = { type: string; data: Record<string, unknown> };[m
 [m
 async function request<T>(path: string, init: RequestInit = {}): Promise<T> {[m
[31m-  if (!apiUrl) throw new Error("VITE_API_URL is not configured. Add it to twiggy-ui/.env.local.");[m
[31m-  if (!supabase) throw new Error("Supabase is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_KEY to twiggy-ui/.env.local.");[m
[31m-  const { data: { session } } = await supabase.auth.getSession();[m
[32m+[m[32m  if (!apiUrl)[m
[32m+[m[32m    throw new Error([m
[32m+[m[32m      "VITE_API_URL is not configured. Add it to twiggy-ui/.env.local.",[m
[32m+[m[32m    );[m
[32m+[m[32m  if (!supabase)[m
[32m+[m[32m    throw new Error([m
[32m+[m[32m      "Supabase is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_KEY to twiggy-ui/.env.local.",[m
[32m+[m[32m    );[m
[32m+[m[32m  const {[m
[32m+[m[32m    data: { session },[m
[32m+[m[32m  } = await supabase.auth.getSession();[m
   const headers = new Headers(init.headers);[m
   headers.set("Accept", "application/json");[m
   if (init.body) headers.set("Content-Type", "application/json");[m
[31m-  if (session?.access_token) headers.set("Authorization", `Bearer ${session.access_token}`);[m
[32m+[m[32m  if (session?.access_token)[m
[32m+[m[32m    headers.set("Authorization", `Bearer ${session.access_token}`);[m
   const response = await fetch(`${apiUrl}${path}`, { ...init, headers });[m
   if (!response.ok) {[m
[31m-    const body = await response.json().catch(() => null) as { detail?: string } | null;[m
[32m+[m[32m    const body = (await response.json().catch(() => null)) as {[m
[32m+[m[32m      detail?: string;[m
[32m+[m[32m    } | null;[m
     throw new Error(body?.detail || `Request failed (${response.status})`);[m
   }[m
   if (response.status === 204) return undefined as T;[m
[36m@@ -95,8 +137,11 @@[m [masync function streamAgentChat([m
 ): Promise<void> {[m
   if (!apiUrl) throw new Error("VITE_API_URL is not configured.");[m
   if (!supabase) throw new Error("Supabase is not configured.");[m
[31m-  const { data: { session } } = await supabase.auth.getSession();[m
[31m-  if (!session?.access_token) throw new Error("Please sign in again to chat with Genie.");[m
[32m+[m[32m  const {[m
[32m+[m[32m    data: { session },[m
[32m+[m[32m  } = await supabase.auth.getSession();[m
[32m+[m[32m  if (!session?.access_token)[m
[32m+[m[32m    throw new Error("Please sign in again to chat with Genie.");[m
 [m
   const response = await fetch(`${apiUrl}/api/agent/chat`, {[m
     method: "POST",[m
[36m@@ -108,8 +153,12 @@[m [masync function streamAgentChat([m
     body: JSON.stringify({ message, conversation_id: conversationId }),[m
   });[m
   if (!response.ok) {[m
[31m-    const body = await response.json().catch(() => null) as { detail?: string } | null;[m
[31m-    throw new Error(body?.detail || `Genie request failed (${response.status}).`);[m
[32m+[m[32m    const body = (await response.json().catch(() => null)) as {[m
[32m+[m[32m      detail?: string;[m
[32m+[m[32m    } | null;[m
[32m+[m[32m    throw new Error([m
[32m+[m[32m      body?.detail || `Genie request failed (${response.status}).`,[m
[32m+[m[32m    );[m
   }[m
   if (!response.body) throw new Error("Genie returned an empty event stream.");[m
 [m
[36m@@ -143,19 +192,30 @@[m [masync function streamAgentChat([m
     }[m
   }[m
   if (buffer.trim()) {[m
[31m-    const dataLine = buffer.split(/\r?\n/).find(line => line.startsWith("data:"));[m
[32m+[m[32m    const dataLine = buffer[m
[32m+[m[32m      .split(/\r?\n/)[m
[32m+[m[32m      .find((line) => line.startsWith("data:"));[m
     if (dataLine) {[m
[31m-      try { onEvent({ type: "message", data: JSON.parse(dataLine.slice(5).trim()) }); }[m
[31m-      catch { throw new Error("Genie sent an invalid final stream event."); }[m
[32m+[m[32m      try {[m
[32m+[m[32m        onEvent({[m
[32m+[m[32m          type: "message",[m
[32m+[m[32m          data: JSON.parse(dataLine.slice(5).trim()),[m
[32m+[m[32m        });[m
[32m+[m[32m      } catch {[m
[32m+[m[32m        throw new Error("Genie sent an invalid final stream event.");[m
[32m+[m[32m      }[m
     }[m
   }[m
 }[m
 [m
[31m-const query = (values: Record<string, string | number | string[] | undefined>) => {[m
[32m+[m[32mconst query = ([m
[32m+[m[32m  values: Record<string, string | number | string[] | undefined>,[m
[32m+[m[32m) => {[m
   const params = new URLSearchParams();[m
   Object.entries(values).forEach(([key, value]) => {[m
[31m-    if (Array.isArray(value)) value.forEach(item => params.append(key, item));[m
[31m-    else if (value !== undefined && value !== "") params.set(key, String(value));[m
[32m+[m[32m    if (Array.isArray(value)) value.forEach((item) => params.append(key, item));[m
[32m+[m[32m    else if (value !== undefined && value !== "")[m
[32m+[m[32m      params.set(key, String(value));[m
   });[m
   const result = params.toString();[m
   return result ? `?${result}` : "";[m
[36m@@ -163,30 +223,71 @@[m [mconst query = (values: Record<string, string | number | string[] | undefined>) =[m
 [m
 export const api = {[m
   profile: () => request<Profile>("/api/profile"),[m
[31m-  updateProfile: (values: Partial<Pick<Profile, "full_name" | "city" | "diet" | "allergens" | "default_budget">>) =>[m
[31m-    request<Profile>("/api/profile", { method: "PATCH", body: JSON.stringify(values) }),[m
[32m+[m[32m  updateProfile: ([m
[32m+[m[32m    values: Partial<[m
[32m+[m[32m      Pick<[m
[32m+[m[32m        Profile,[m
[32m+[m[32m        "full_name" | "city" | "diet" | "allergens" | "default_budget"[m
[32m+[m[32m      >[m
[32m+[m[32m    >,[m
[32m+[m[32m  ) =>[m
[32m+[m[32m    request<Profile>("/api/profile", {[m
[32m+[m[32m      method: "PATCH",[m
[32m+[m[32m      body: JSON.stringify(values),[m
[32m+[m[32m    }),[m
   addresses: () => request<Address[]>("/api/profile/addresses"),[m
[31m-  addAddress: (value: Omit<Address, "id">) => request<Address>("/api/profile/addresses", { method: "POST", body: JSON.stringify(value) }),[m
[31m-  updateAddress: (id: string, value: Partial<Omit<Address, "id">>) => request<Address>(`/api/profile/addresses/${id}`, { method: "PATCH", body: JSON.stringify(value) }),[m
[31m-  removeAddress: (id: string) => request<void>(`/api/profile/addresses/${id}`, { method: "DELETE" }),[m
[31m-  dishes: (filters: { search?: string; diet?: Diet; exclude_allergens?: string[]; max_price?: number; spice_level?: number }) =>[m
[31m-    request<Dish[]>(`/api/dishes${query(filters)}`),[m
[31m-  restaurants: (city: string) => request<Restaurant[]>(`/api/restaurants${query({ city })}`),[m
[31m-  restaurant: (id: string) => request<RestaurantDetail>(`/api/restaurants/${id}`),[m
[31m-  restaurantMenu: (id: string, filters: { diet: Diet; exclude_allergens: string[] }) =>[m
[31m-    request<Dish[]>(`/api/restaurants/${id}/menu${query(filters)}`),[m
[32m+[m[32m  addAddress: (value: Omit<Address, "id">) =>[m
[32m+[m[32m    request<Address>("/api/profile/addresses", {[m
[32m+[m[32m      method: "POST",[m
[32m+[m[32m      body: JSON.stringify(value),[m
[32m+[m[32m    }),[m
[32m+[m[32m  updateAddress: (id: string, value: Partial<Omit<Address, "id">>) =>[m
[32m+[m[32m    request<Address>(`/api/profile/addresses/${id}`, {[m
[32m+[m[32m      method: "PATCH",[m
[32m+[m[32m      body: JSON.stringify(value),[m
[32m+[m[32m    }),[m
[32m+[m[32m  removeAddress: (id: string) =>[m
[32m+[m[32m    request<void>(`/api/profile/addresses/${id}`, { method: "DELETE" }),[m
[32m+[m[32m  dishes: (filters: {[m
[32m+[m[32m    search?: string;[m
[32m+[m[32m    diet?: Diet;[m
[32m+[m[32m    exclude_allergens?: string[];[m
[32m+[m[32m    max_price?: number;[m
[32m+[m[32m    spice_level?: number;[m
[32m+[m[32m  }) => request<Dish[]>(`/api/dishes${query(filters)}`),[m
[32m+[m[32m  restaurants: (city: string) =>[m
[32m+[m[32m    request<Restaurant[]>(`/api/restaurants${query({ city })}`),[m
[32m+[m[32m  restaurant: (id: string) =>[m
[32m+[m[32m    request<RestaurantDetail>(`/api/restaurants/${id}`),[m
[32m+[m[32m  restaurantMenu: ([m
[32m+[m[32m    id: string,[m
[32m+[m[32m    filters: { diet: Diet; exclude_allergens: string[] },[m
[32m+[m[32m  ) => request<Dish[]>(`/api/restaurants/${id}/menu${query(filters)}`),[m
   cart: () => request<Cart>("/api/cart"),[m
   addCartItem: (dish_id: string, quantity = 1) =>[m
[31m-    request<CartItem>("/api/cart/items", { method: "POST", body: JSON.stringify({ dish_id, quantity }) }),[m
[32m+[m[32m    request<CartItem>("/api/cart/items", {[m
[32m+[m[32m      method: "POST",[m
[32m+[m[32m      body: JSON.stringify({ dish_id, quantity }),[m
[32m+[m[32m    }),[m
   updateCartItem: (id: string, quantity: number) =>[m
[31m-    request<CartItem>(`/api/cart/items/${id}`, { method: "PATCH", body: JSON.stringify({ quantity }) }),[m
[31m-  removeCartItem: (id: string) => request<void>(`/api/cart/items/${id}`, { method: "DELETE" }),[m
[32m+[m[32m    request<CartItem>(`/api/cart/items/${id}`, {[m
[32m+[m[32m      method: "PATCH",[m
[32m+[m[32m      body: JSON.stringify({ quantity }),[m
[32m+[m[32m    }),[m
[32m+[m[32m  removeCartItem: (id: string) =>[m
[32m+[m[32m    request<void>(`/api/cart/items/${id}`, { method: "DELETE" }),[m
   favorites: () => request<Favorite[]>("/api/favorites"),[m
[31m-  addFavorite: (dish_id: string) => request<Favorite>(`/api/favorites/${dish_id}`, { method: "POST" }),[m
[31m-  removeFavorite: (dish_id: string) => request<void>(`/api/favorites/${dish_id}`, { method: "DELETE" }),[m
[31m-  previewOrder: () => request<OrderPreview>("/api/orders/preview", { method: "POST" }),[m
[32m+[m[32m  addFavorite: (dish_id: string) =>[m
[32m+[m[32m    request<Favorite>(`/api/favorites/${dish_id}`, { method: "POST" }),[m
[32m+[m[32m  removeFavorite: (dish_id: string) =>[m
[32m+[m[32m    request<void>(`/api/favorites/${dish_id}`, { method: "DELETE" }),[m
[32m+[m[32m  previewOrder: () =>[m
[32m+[m[32m    request<OrderPreview>("/api/orders/preview", { method: "POST" }),[m
   placeOrder: (confirmation_id: string) =>[m
[31m-    request<Order>("/api/orders", { method: "POST", body: JSON.stringify({ confirmation_id }) }),[m
[32m+[m[32m    request<Order>("/api/orders", {[m
[32m+[m[32m      method: "POST",[m
[32m+[m[32m      body: JSON.stringify({ confirmation_id }),[m
[32m+[m[32m    }),[m
   orders: () => request<Order[]>("/api/orders?limit=50"),[m
   agentChat: streamAgentChat,[m
   logout: () => {[m
