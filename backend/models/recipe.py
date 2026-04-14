from pydantic import BaseModel
from typing import Optional, List


class RecipeIngredientItem(BaseModel):
    ingredient_id: int
    ratio_percent: float
    weight_g: float


class RecipeBase(BaseModel):
    name: str
    description: Optional[str] = None
    target_protein: float = 0.0
    target_fat: float = 0.0
    target_carbs: float = 0.0
    target_fiber: float = 0.0
    target_calories: float = 0.0
    client_id: Optional[int] = None
    status: str = "draft"
    total_weight: float = 1000.0


class RecipeCreate(RecipeBase):
    ingredients: Optional[List[RecipeIngredientItem]] = []


class Recipe(RecipeBase):
    id: int
    predicted_lead_time_days: Optional[int] = 7
    confidence_score: Optional[float] = 0.0
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


class RecipeGenerateRequest(BaseModel):
    name: str
    description: Optional[str] = None
    target_protein: float = Field(ge=0, le=100)
    target_fat: float = Field(ge=0, le=100)
    target_carbs: float = Field(ge=0, le=100)
    target_fiber: float = Field(ge=0, le=100)
    target_calories: float = Field(ge=0)
    total_weight: float = Field(default=1000.0, ge=100)
    client_id: Optional[int] = None
    constraints: Optional[str] = None


class LeadTimeRequest(BaseModel):
    recipe_id: int
    complexity_level: Optional[str] = "medium"
