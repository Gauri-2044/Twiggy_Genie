"""User profile and saved-address endpoints.

API root: /api/profile
Profile fields: diet, allergens, city, and default budget.

GET    /api/profile                  Current user profile
PATCH  /api/profile                  Update profile
GET    /api/profile/addresses        Get saved addresses
POST   /api/profile/addresses        Add address
PATCH  /api/profile/addresses/{id}   Update address
DELETE /api/profile/addresses/{id}   Remove address

Signup, login, and logout are handled by Supabase Auth.
"""

from fastapi import APIRouter, Response, status

from controllers.users import (
    add_address,
    get_addresses,
    get_profile,
    remove_address,
    update_address,
    update_profile,
)
from schemas.address import AddressResponse
from schemas.profile import ProfileResponse

router = APIRouter(prefix="/api/profile", tags=["Profile"])

router.add_api_route(
    "",
    get_profile,
    methods=["GET"],
    response_model=ProfileResponse,
)
router.add_api_route(
    "",
    update_profile,
    methods=["PATCH"],
    response_model=ProfileResponse,
)
router.add_api_route(
    "/addresses",
    get_addresses,
    methods=["GET"],
    response_model=list[AddressResponse],
)
router.add_api_route(
    "/addresses",
    add_address,
    methods=["POST"],
    response_model=AddressResponse,
    status_code=status.HTTP_201_CREATED,
)
router.add_api_route(
    "/addresses/{id}",
    update_address,
    methods=["PATCH"],
    response_model=AddressResponse,
)
router.add_api_route(
    "/addresses/{id}",
    remove_address,
    methods=["DELETE"],
    response_class=Response,
    status_code=status.HTTP_204_NO_CONTENT,
)