# Twiggy Genie UI

The UI reads menus, profiles, carts, and orders from the Commerce API. Authentication uses Supabase Auth; no menu or order data is bundled in the UI.

## Configure

Copy `.env.example` to `.env.local` and set the Supabase project URL and anon key. Set `VITE_API_URL` to the running Commerce API origin (default `http://127.0.0.1:8000`). Keep `.env.local` private.

The API must have its database migrations applied and catalog data loaded. Start the API from `app` with `uv run uvicorn main:app --reload`. Configure Supabase Auth to allow the UI's local URL as a redirect origin if email confirmation is enabled.

Install dependencies with `npm install` and start the UI with `npm run dev`. Open the Vite URL, then sign up or log in. New accounts are prompted to create their profile through the API.

The search bar queries `/api/dishes`; it is not an AI agent conversation. The `/api/agent` endpoints still require an agent provider and conversation storage.
