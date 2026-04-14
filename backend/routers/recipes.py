from fastapi import APIRouter, HTTPException
from typing import List, Optional
from database import get_db
from models.recipe import RecipeCreate, RecipeGenerateRequest, LeadTimeRequest
from agents.recipe_agent import RecipeAgent
import json

router = APIRouter(prefix="/recipes", tags=["레시피관리"])
recipe_agent = RecipeAgent()


@router.get("")
def list_recipes(status: Optional[str] = None):
    conn = get_db()
    query = "SELECT * FROM recipes"
    params = []
    if status:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY created_at DESC"
    rows = conn.execute(query, params).fetchall()
    result = []
    for row in rows:
        r = dict(row)
        r["ingredients"] = _get_recipe_ingredients(conn, r["id"])
        result.append(r)
    conn.close()
    return result


@router.get("/{recipe_id}")
def get_recipe(recipe_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")
    r = dict(row)
    r["ingredients"] = _get_recipe_ingredients(conn, recipe_id)
    conn.close()
    return r


@router.post("/generate")
def generate_recipe(body: RecipeGenerateRequest):
    """AI 레시피 자동 생성"""
    conn = get_db()
    ingredients = [dict(r) for r in conn.execute("SELECT * FROM ingredients").fetchall()]

    result = recipe_agent.generate(body.model_dump(), ingredients)

    # 레시피 DB 저장
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO recipes (name, description, target_protein, target_fat, target_carbs, target_fiber, target_calories, client_id, status, total_weight, predicted_lead_time_days, confidence_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ai_generated', ?, ?, ?)
    """, (
        body.name, body.description or result["recipe_type"],
        body.target_protein, body.target_fat, body.target_carbs,
        body.target_fiber, body.target_calories, body.client_id, body.total_weight,
        result["lead_time"].get("total_days", 7), 0.82,
    ))
    recipe_id = cursor.lastrowid

    for item in result["ingredients"]:
        cursor.execute("""
            INSERT INTO recipe_ingredients (recipe_id, ingredient_id, ratio_percent, weight_g)
            VALUES (?, ?, ?, ?)
        """, (recipe_id, item["ingredient_id"], item["ratio_percent"], item["weight_g"]))
    conn.commit()
    conn.close()

    return {**result, "recipe_id": recipe_id, "status": "ai_generated"}


@router.post("/predict-leadtime")
def predict_lead_time(body: LeadTimeRequest):
    """개발 리드타임 예측"""
    return recipe_agent.predict_lead_time(body.recipe_id, body.complexity_level)


@router.put("/{recipe_id}/status")
def update_status(recipe_id: int, status: str):
    conn = get_db()
    conn.execute("UPDATE recipes SET status = ? WHERE id = ?", (status, recipe_id))
    conn.commit()
    conn.close()
    return {"message": f"상태 변경: {status}"}


@router.delete("/{recipe_id}")
def delete_recipe(recipe_id: int):
    conn = get_db()
    conn.execute("DELETE FROM recipes WHERE id = ?", (recipe_id,))
    conn.commit()
    conn.close()
    return {"message": "삭제 완료"}


def _get_recipe_ingredients(conn, recipe_id: int):
    rows = conn.execute("""
        SELECT ri.*, i.name, i.category, i.protein, i.fat, i.carbs, i.fiber, i.calories
        FROM recipe_ingredients ri
        JOIN ingredients i ON ri.ingredient_id = i.id
        WHERE ri.recipe_id = ?
        ORDER BY ri.ratio_percent DESC
    """, (recipe_id,)).fetchall()
    return [dict(r) for r in rows]
