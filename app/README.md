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