from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from db import get_db
from main import app
from services import catalog_service


def test_dish_search_accepts_omitted_allergen_filter(monkeypatch) -> None:
    search = AsyncMock(return_value=([], 0))
    monkeypatch.setattr(catalog_service, "search_dishes", search)

    async def fake_db():
        yield object()

    app.dependency_overrides[get_db] = fake_db
    try:
        response = TestClient(app).get(
            "/api/dishes",
            params={"search": "paneer", "diet": "veg", "max_price": "500"},
        )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    assert response.json() == []
    assert search.await_args.args[1].exclude_allergens == []
