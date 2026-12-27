"""Authentication endpoints.

Supabase Auth handles signup, login, and logout.

GET /api/auth/me  Get the current application user
"""

from fastapi import APIRouter

from controllers.auth import auth_me

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
router.add_api_route("/me", auth_me, methods=["GET"])
