from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class IngredientBase(BaseModel):
    name: str
    name_en: Optional[str] = None
    category: Optional[str] = None
    protein: float = 0.0
    fat: float = 0.0
    carbs: float = 0.0
    fiber: float = 0.0
    sugar: float = 0.0
    sodium: float = 0.0
    calories: float = 0.0
    vegan_certified: int = 1
    allergen: Optional[str] = None
    unit: str = "g"
    cost_per_100g: float = 0.0


class IngredientCreate(IngredientBase):
    pass


class IngredientUpdate(BaseModel):
    name: Optional[str] = None
    name_en: Optional[str] = None
    category: Optional[str] = None
    protein: Optional[float] = None
    fat: Optional[float] = None
    carbs: Optional[float] = None
    fiber: Optional[float] = None
    sugar: Optional[float] = None
    sodium: Optional[float] = None
    calories: Optional[float] = None
    vegan_certified: Optional[int] = None
    allergen: Optional[str] = None
    unit: Optional[str] = None
    cost_per_100g: Optional[float] = None


class Ingredient(IngredientBase):
    id: int
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
