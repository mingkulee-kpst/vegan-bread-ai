from pydantic import BaseModel
from typing import Optional


class ClientRequestBase(BaseModel):
    client_name: str
    requirements: Optional[str] = None
    target_protein: Optional[float] = None
    target_fat: Optional[float] = None
    target_carbs: Optional[float] = None
    target_fiber: Optional[float] = None
    target_calories: Optional[float] = None
    constraints: Optional[str] = None


class ClientRequestCreate(ClientRequestBase):
    pass


class ClientRequestUpdate(BaseModel):
    status: Optional[str] = None
    result_recipe_id: Optional[int] = None


class ClientRequest(ClientRequestBase):
    id: int
    status: str = "pending"
    result_recipe_id: Optional[int] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
