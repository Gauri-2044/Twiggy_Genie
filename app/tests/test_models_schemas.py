from datetime import datetime, timezone
from decimal import Decimal
import asyncio
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import configure_mappers

import models
from db import Base
from models.profile import DietType, Profile
from schemas.address import AddressUpdate
from schemas.dish import DishFilter, DishResponse
from schemas.eval import EvalTokenRequest, EvalTokenResponse
from schemas.profile import ProfileCreate, ProfileResponse, ProfileUpdate


def test_model_metadata_and_one_to_one_profile_relationship() -> None:
    configure_mappers()
    profile = Base.metadata.tables["profiles"]
    assert profile.c.id.primary_key
    assert {foreign_key.target_fullname for foreign_key in profile.c.id.foreign_keys} == {
        "users.id"
    }
    assert profile.c.default_budget.type.precision == 10
    assert profile.c.default_budget.type.scale == 2
    assert {"addresses", "favorites"} <= set(Base.metadata.tables)
    assert models.User.profile.property.uselist is False


def test_integrity_checks_are_attached_to_the_intended_tables() -> None:
    expected = {
        "carts": {"ck_carts_version_positive"},
        "dishes": {"ck_dishes_spice_level", "ck_dishes_veg_type"},
        "confirmations": {"ck_confirmations_cart_version", "ck_confirmations_total"},
        "order_items": {"ck_order_items_unit_price", "ck_order_items_quantity"},
        "order_events": {"ck_order_events_status"},
    }
    for table_name, names in expected.items():
        actual = {
            constraint.name
            for constraint in Base.metadata.tables[table_name].constraints
        }
        assert names <= actual


def test_profile_schema_normalizes_allergens_and_serializes_orm() -> None:
    payload = ProfileCreate(
        full_name=" Twiggy User ",
        city=" Nagpur ",
        diet="veg",
        allergens=[" Peanuts ", "", "MILK"],
        default_budget="450.50",
    )
    assert payload.allergens == ["peanuts", "milk"]
    assert payload.city == "Nagpur"

    profile = Profile(
        id=uuid4(),
        full_name=payload.full_name,
        city=payload.city,
        diet=DietType.VEG,
        allergens=payload.allergens,
        default_budget=payload.default_budget,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )
    response = ProfileResponse.model_validate(profile)
    assert response.id == profile.id
    assert response.default_budget == Decimal("450.50")


def test_profile_patch_distinguishes_omitted_fields_from_null() -> None:
    patch = ProfileUpdate(phone=None)
    assert patch.model_dump(exclude_unset=True) == {"phone": None}
    with pytest.raises(ValidationError):
        ProfileUpdate(city=None)


def test_profile_rejects_invalid_diet_and_budget() -> None:
    with pytest.raises(ValidationError):
        ProfileCreate(
            full_name="User",
            city="Nagpur",
            diet="pescatarian",
        )
    with pytest.raises(ValidationError):
        ProfileCreate(
            full_name="User",
            city="Nagpur",
            diet="veg",
            default_budget=0,
        )


def test_address_patch_rejects_null_for_non_nullable_fields() -> None:
    assert AddressUpdate(label="Home").label == "Home"
    with pytest.raises(ValidationError):
        AddressUpdate(city=None)


def test_dish_schema_converts_stored_paise_to_rupees() -> None:
    dish = DishResponse(
        id="D0001",
        restaurant_id="R001",
        name="Dosa",
        veg_type="veg",
        jain_friendly=False,
        spice_level=2,
        allergens=None,
        price=343,
        prep_minutes=10,
        rating=4.1,
        is_available=True,
    )
    assert dish.price == Decimal("3.43")


def test_eval_token_contract_keeps_required_fields() -> None:
    request = EvalTokenRequest(
        diet="veg",
        allergens=[" Peanuts "],
        city=" Nagpur ",
        budget=500,
    )
    assert request.model_dump() == {
        "diet": "veg",
        "allergens": ["peanuts"],
        "city": "Nagpur",
        "budget": 500,
    }
    assert EvalTokenResponse(token="eval-token").model_dump() == {
        "token": "eval-token"
    }


def test_address_repository_scopes_queries_to_the_user() -> None:
    from repositories.address_repository import get_address

    db = AsyncMock()
    db.scalar.return_value = None
    user_id = uuid4()
    address_id = uuid4()

    assert asyncio.run(get_address(db, user_id, address_id)) is None
    statement = db.scalar.await_args.args[0]
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert "addresses.user_id" in sql
    assert "addresses.id" in sql
    assert user_id in statement.compile(dialect=postgresql.dialect()).params.values()


def test_dish_repository_rejects_unavailable_delivery_eta_filter() -> None:
    from repositories.dish_repository import search_dishes

    db = AsyncMock()
    with pytest.raises(ValueError, match="Delivery ETA"):
        asyncio.run(search_dishes(db, DishFilter(max_eta=15)))
    db.scalars.assert_not_awaited()
    db.scalar.assert_not_awaited()


def test_confirmation_consumption_is_atomic_and_user_scoped() -> None:
    from repositories.confirmation_repository import consume_confirmation

    db = AsyncMock()
    db.scalar.return_value = None
    user_id = uuid4()
    cart_id = uuid4()
    token_hash = "a" * 64

    result = asyncio.run(
        consume_confirmation(
            db,
            user_id=user_id,
            cart_id=cart_id,
            cart_version=4,
            token_hash=token_hash,
        )
    )
    assert result is None
    statement = db.scalar.await_args.args[0]
    sql = str(statement.compile(dialect=postgresql.dialect()))
    assert sql.startswith("UPDATE confirmations")
    assert "used_at IS NULL" in sql
    assert "expires_at >" in sql
    assert "user_id" in sql and "cart_id" in sql and "cart_version" in sql
