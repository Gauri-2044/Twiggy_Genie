from typing import Literal
from uuid import UUID

from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from pydantic import BaseModel, ValidationError
from starlette.exceptions import HTTPException

from commerce_client import CommerceAPIError, CommerceClient


class CommerceClientHolder:
    def __init__(self) -> None:
        self._client: CommerceClient | None = None

    def install(self, client: CommerceClient) -> None:
        self._client = client

    def clear(self) -> None:
        self._client = None

    def get(self) -> CommerceClient:
        if self._client is None:
            raise RuntimeError("Commerce client is not available outside server lifespan")
        return self._client


class AuthenticatedUserResponse(BaseModel):
    id: UUID
    auth_provider: Literal["evaluation", "supabase"]


class CommerceTokenVerifier(TokenVerifier):
    def __init__(self, clients: CommerceClientHolder) -> None:
        self._clients = clients

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            identity_data = await self._clients.get().get(
                "/api/auth/me",
                bearer_token=token,
            )
        except CommerceAPIError as error:
            if error.status_code in (401, 403):
                return None
            raise HTTPException(
                status_code=503,
                detail="Unable to verify bearer token with the Commerce API.",
            ) from None

        try:
            identity = AuthenticatedUserResponse.model_validate(identity_data)
        except ValidationError:
            return None

        return AccessToken(
            token=token,
            client_id=identity.auth_provider,
            scopes=["commerce"],
            subject=str(identity.id),
            claims={"auth_provider": identity.auth_provider},
        )


def current_bearer_token() -> str:
    access_token = get_access_token()
    if access_token is None or access_token.subject is None:
        raise PermissionError("An authenticated Commerce API bearer token is required.")
    return access_token.token
