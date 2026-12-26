## Commands :

#### Installing UV :

- uv python install 3.13
- uv init --no-package --python 3.13
- uv add -r requirements.txt

#### DB and migration :
- Initial Migration setup Command : uv run alembic init -t async migrations

- Verify Configs for DB: uv run python -c "from config import settings; from sqlalchemy.engine import make_url; u=make_url(settings.DB_URL); print('Host:',u.host); print('Port:',u.port); print('Driver:',u.drivername)"

- uv run alembic revision --autogenerate -m "initial schema"
- uv run alembic upgrade head
- uv run alembic current

###### Errors During Setup:
- UV installation Powershell policy block


### DB Seeding:
Data Given by Challenge
- 120 restaurants
- 3,000 dishes
- 6 cities

The seed command validates the CSV data and upserts it into the configured PostgreSQL database. Set `DB_URL` in `app/.env` to your Supabase connection using the async SQLAlchemy driver (for example, `postgresql+asyncpg://...`) and apply migrations before seeding:

```powershell
uv run alembic upgrade head
uv run python -m scripts.loader
```

#### Supabase Auth Setup
Install the Supabase JS client in the UI:

```powershell
npm install @supabase/supabase-js
```

Configure `SUPABASE_URL` and `SUPABASE_KEY` in `app/.env`; `SUPABASE_KEY` must be the public anon/publishable key, not a service-role key. Normal users sign in with Supabase and send the Supabase access token as `Authorization: Bearer <token>`.

The UI is a separate Vite project, so it does not read `app/.env`. If you wire `twiggy-ui/src/lib/supabase.ts` to the UI login, create `twiggy-ui/.env` with `VITE_SUPABASE_URL` and `VITE_SUPABASE_KEY`.

To run the backend API from `app/`:

```powershell
uv run fastapi dev main.py
```

Evaluation/MCP tokens can be issued with:

```http
POST /api/eval/token
Content-Type: application/json

{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```

The response is `{"token": "eval_..."}`. Evaluation tokens expire after `EVAL_TOKEN_TTL_SECONDS` (default: 3600); only their SHA-256 hashes are stored. The budget is in rupees and is stored in paise. Both token types resolve to the application `User` through `get_current_user`; non-FastAPI integrations such as MCP can call `resolve_current_user(token, db)`.

Apply the new user schema migration with `uv run alembic upgrade head`.