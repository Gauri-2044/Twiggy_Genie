import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from models.address import Address
from models.profile import DietType, Profile
from schemas.address import AddressCreate
from schemas.profile import ProfileUpdate
from db import get_db
from main import app
from services import address_service, profile_service
from services.errors import InvalidResourceData


def test_profile_city_is_canonicalized_and_unknown_city_is_rejected() -> None:
    assert profile_service.canonical_city("  mUmBaI ") == "Mumbai"
    with pytest.raises(InvalidResourceData, match="Unsupported city"):
        profile_service.canonical_city("Nagpur")


def test_profile_patch_initializes_missing_profile_with_required_fields(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_id = uuid4()
    profile = Profile(
        id=user_id,
        full_name="A User",
        city="Pune",
        diet=DietType.VEG,
        allergens=[],
        default_budget=Decimal("500.00"),
    )
    create = AsyncMock(return_value=profile)
    monkeypatch.setattr(
        profile_service,
        "repository_get_profile",
        AsyncMock(return_value=None),
    )
    monkeypatch.setattr(profile_service, "repository_create_profile", create)
    db = AsyncMock()

    result = asyncio.run(
        profile_service.update_profile(
            db,
            user_id,
            ProfileUpdate(full_name="A User", city="pune", diet="veg"),
        )
    )

    assert result is profile
    assert create.await_args.args[1] == user_id
    assert create.await_args.args[2].city == "Pune"
    assert create.await_args.args[2].default_budget == Decimal("500.00")
    db.commit.assert_awaited_once()


def test_missing_profile_requires_initialization_fields_and_rolls_back() -> None:
    db = AsyncMock()
    db.get.return_value = None
    with pytest.raises(InvalidResourceData, match="initialized"):
        asyncio.run(
            profile_service.update_profile(
                db,
                uuid4(),
                ProfileUpdate(phone="555-0100"),
            )
        )
    db.rollback.assert_awaited_once()
    db.commit.assert_not_awaited()


def test_first_address_becomes_default_and_city_is_canonicalized(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_id = uuid4()
    address = Address(
        id=uuid4(),
        user_id=user_id,
        label="Home",
        address_line="1 Main Street",
        city="Mumbai",
        state="Maharashtra",
        postal_code="400001",
        is_default=False,
    )
    lock = AsyncMock()
    list_addresses = AsyncMock(return_value=[])
    create = AsyncMock(return_value=address)
    set_default = AsyncMock()
    monkeypatch.setattr(address_service, "lock_user_for_update", lock)
    monkeypatch.setattr(address_service, "repository_list_addresses", list_addresses)
    monkeypatch.setattr(address_service, "repository_create_address", create)
    monkeypatch.setattr(address_service, "set_default_address", set_default)
    db = AsyncMock()

    result = asyncio.run(
        address_service.create_address(
            db,
            user_id,
            AddressCreate(
                label="Home",
                address_line="1 Main Street",
                city="mumbai",
                state="Maharashtra",
                postal_code="400001",
            ),
        )
    )

    assert result.is_default is True
    assert create.await_args.args[2].city == "Mumbai"
    lock.assert_awaited_once_with(db, user_id)
    set_default.assert_awaited_once_with(db, user_id, address.id)
    db.commit.assert_awaited_once()


def test_deleting_default_address_promotes_next_address(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_id = uuid4()
    default_address = Address(
        id=uuid4(),
        user_id=user_id,
        label="Old",
        address_line="1 Main Street",
        city="Delhi",
        state="Delhi",
        postal_code="110001",
        is_default=True,
    )
    replacement = Address(
        id=uuid4(),
        user_id=user_id,
        label="Work",
        address_line="2 Park Road",
        city="Delhi",
        state="Delhi",
        postal_code="110002",
        is_default=False,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    lock = AsyncMock()
    get_address = AsyncMock(return_value=default_address)
    delete = AsyncMock(return_value=True)
    list_addresses = AsyncMock(return_value=[replacement])
    set_default = AsyncMock()
    monkeypatch.setattr(address_service, "lock_user_for_update", lock)
    monkeypatch.setattr(address_service, "repository_get_address", get_address)
    monkeypatch.setattr(address_service, "repository_delete_address", delete)
    monkeypatch.setattr(address_service, "repository_list_addresses", list_addresses)
    monkeypatch.setattr(address_service, "set_default_address", set_default)
    db = AsyncMock()

    asyncio.run(
        address_service.delete_address(db, user_id, default_address.id)
    )

    delete.assert_awaited_once_with(db, user_id, default_address.id)
    set_default.assert_awaited_once_with(db, user_id, replacement.id)
    assert replacement.is_default is True
    db.commit.assert_awaited_once()


def test_profile_endpoint_requires_authentication() -> None:
    async def override_db():
        yield AsyncMock()

    app.dependency_overrides[get_db] = override_db
    client = TestClient(app)
    try:
        response = client.get("/api/profile")
    finally:
        client.close()
        app.dependency_overrides.clear()

    assert response.status_code == 401
