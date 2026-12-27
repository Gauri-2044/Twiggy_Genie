from collections.abc import Mapping
from typing import Any, Literal, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

HttpMethod = Literal["GET", "POST", "PATCH", "DELETE"]
JsonBody = BaseModel | Mapping[str, Any]
ResponseT = TypeVar("ResponseT", bound=BaseModel)


class CommerceAPIError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        code: str,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.status_code = status_code


def validate_response(
    schema: type[ResponseT],
    payload: Any,
) -> ResponseT:
    try:
        return schema.model_validate(payload)
    except ValidationError:
        raise CommerceAPIError(
            "Commerce API returned a response that does not match its schema.",
            code="invalid_response",
        ) from None


class CommerceClient:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self.client = client

    async def request(
        self,
        method: HttpMethod,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: JsonBody | None = None,
        bearer_token: str | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> Any | None:
        headers: dict[str, str] = {}
        if bearer_token is not None:
            headers["Authorization"] = f"Bearer {bearer_token}"

        request_options: dict[str, Any] = {
            "params": params,
            "headers": headers,
        }
        if json_body is not None:
            request_options["json"] = (
                json_body.model_dump(mode="json")
                if isinstance(json_body, BaseModel)
                else json_body
            )
        if timeout is not None:
            request_options["timeout"] = timeout

        try:
            response = await self.client.request(
                method,
                endpoint,
                **request_options,
            )
        except httpx.TimeoutException:
            raise CommerceAPIError(
                "Commerce API request timed out.",
                code="timeout",
            ) from None
        except httpx.RequestError:
            raise CommerceAPIError(
                "Commerce API is unavailable.",
                code="unavailable",
            ) from None

        if response.is_error:
            status_code = response.status_code
            if status_code in (401, 403):
                message = "Commerce API authentication failed or is not authorized."
                code = "unauthorized"
            elif status_code == 404:
                message = "The requested Commerce API resource was not found."
                code = "not_found"
            elif status_code == 409:
                message = "The Commerce API request conflicts with current state."
                code = "conflict"
            else:
                message = f"Commerce API returned HTTP {status_code}."
                code = "http_error"
            raise CommerceAPIError(
                message,
                code=code,
                status_code=status_code,
            )

        if response.status_code == httpx.codes.NO_CONTENT or not response.content:
            return None

        try:
            return response.json()
        except ValueError:
            raise CommerceAPIError(
                "Commerce API returned an invalid JSON response.",
                code="invalid_response",
                status_code=response.status_code,
            ) from None

    async def get(
        self,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        bearer_token: str | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> Any | None:
        return await self.request(
            "GET",
            endpoint,
            params=params,
            bearer_token=bearer_token,
            timeout=timeout,
        )

    async def post(
        self,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: JsonBody | None = None,
        bearer_token: str | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> Any | None:
        return await self.request(
            "POST",
            endpoint,
            params=params,
            json_body=json_body,
            bearer_token=bearer_token,
            timeout=timeout,
        )

    async def patch(
        self,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: JsonBody | None = None,
        bearer_token: str | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> Any | None:
        return await self.request(
            "PATCH",
            endpoint,
            params=params,
            json_body=json_body,
            bearer_token=bearer_token,
            timeout=timeout,
        )

    async def delete(
        self,
        endpoint: str,
        *,
        params: Mapping[str, Any] | None = None,
        bearer_token: str | None = None,
        timeout: float | httpx.Timeout | None = None,
    ) -> Any | None:
        return await self.request(
            "DELETE",
            endpoint,
            params=params,
            bearer_token=bearer_token,
            timeout=timeout,
        )
