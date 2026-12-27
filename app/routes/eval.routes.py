"""Evaluation endpoint.

API root: /api/eval

POST /api/eval/token  Create a fresh test user and return an MCP bearer token
"""

from fastapi import APIRouter

from controllers.eval import EvalTokenRequest, create_eval_token

router = APIRouter(prefix="/api/eval", tags=["Evaluation"])
router.add_api_route(
    "/token",
    create_eval_token,
    methods=["POST"],
    response_model=dict[str, str],
)
