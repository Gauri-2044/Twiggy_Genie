# Twiggy Genie UI
Needs Node 20+.

    npm install
    npm run dev      # open the URL it prints
    npm run build    # type-check and production build

- This is a demo: dishes ([src/data.ts](src/data.ts)) and the agent (`ask` in [src/App.tsx](src/App.tsx)) are mocks. Login is demo-only and checks no password.
- Connect your backend by replacing those with API / streaming chat calls.
- Food rules here are for UI only. Enforce them again on the server.
- Voice input works in browsers with Web Speech support, such as Chrome.
- A Supabase client and auth service exist in `src/lib/supabase.ts` and `src/services/auth.service.ts`, but the demo login currently does not call them.

To enable that Supabase client, create `twiggy-ui/.env` with Vite-prefixed variables:

```dotenv
VITE_SUPABASE_URL=https://<project-ref>.supabase.co
VITE_SUPABASE_KEY=<public-anon-or-publishable-key>
```
