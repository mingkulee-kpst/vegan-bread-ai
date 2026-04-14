from fastapi import APIRouter, HTTPException
from typing import List, Optional
from database import get_db
from models.ingredient import Ingredient, IngredientCreate, IngredientUpdate

router = APIRouter(prefix="/ingredients", tags=["재료관리"])


@router.get("", response_model=List[dict])
def list_ingredients(category: Optional[str] = None, search: Optional[str] = None):
    conn = get_db()
    cursor = conn.cursor()
    query = "SELECT * FROM ingredients WHERE 1=1"
    params = []
    if category:
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (name LIKE ? OR name_en LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    query += " ORDER BY category, name"
    rows = cursor.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.get("/categories")
def get_categories():
    conn = get_db()
    rows = conn.execute("SELECT DISTINCT category FROM ingredients ORDER BY category").fetchall()
    conn.close()
    return [r["category"] for r in rows if r["category"]]


@router.get("/{ingredient_id}")
def get_ingredient(ingredient_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM ingredients WHERE id = ?", (ingredient_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="재료를 찾을 수 없습니다.")
    return dict(row)


@router.post("", status_code=201)
def create_ingredient(body: IngredientCreate):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO ingredients (name, name_en, category, protein, fat, carbs, fiber, sugar, sodium, calories, vegan_certified, allergen, unit, cost_per_100g)
        VALUES (:name, :name_en, :category, :protein, :fat, :carbs, :fiber, :sugar, :sodium, :calories, :vegan_certified, :allergen, :unit, :cost_per_100g)
    """, body.model_dump())
    ing_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {"id": ing_id, "message": "재료가 추가되었습니다."}


@router.put("/{ingredient_id}")
def update_ingredient(ingredient_id: int, body: IngredientUpdate):
    conn = get_db()
    row = conn.execute("SELECT * FROM ingredients WHERE id = ?", (ingredient_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="재료를 찾을 수 없습니다.")
    update_data = {k: v for k, v in body.model_dump().items() if v is not None}
    if update_data:
        fields = ", ".join(f"{k} = :{k}" for k in update_data)
        update_data["id"] = ingredient_id
        conn.execute(f"UPDATE ingredients SET {fields} WHERE id = :id", update_data)
        conn.commit()
    conn.close()
    return {"message": "업데이트 완료"}


@router.delete("/{ingredient_id}")
def delete_ingredient(ingredient_id: int):
    conn = get_db()
    conn.execute("DELETE FROM ingredients WHERE id = ?", (ingredient_id,))
    conn.commit()
    conn.close()
    return {"message": "삭제 완료"}
