from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from schemas.dish import DishResponse


class FavoriteResponse(BaseModel):
    id: UUID
    dish: DishResponse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
