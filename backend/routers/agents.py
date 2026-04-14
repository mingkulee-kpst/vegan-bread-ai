from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
from database import get_db
from agents.nutrition_agent import NutritionAgent
from agents.optimization_agent import OptimizationAgent
from agents.process_agent import ProcessAgent, PROCESS_STAGES

router = APIRouter(prefix="/agents", tags=["AI Agent"])
nutrition_agent = NutritionAgent()
optimization_agent = OptimizationAgent()
process_agent = ProcessAgent()


# ─── Request Schemas ───────────────────────────────────────────────────────

class NutritionAnalyzeRequest(BaseModel):
    ingredient_ids: List[int]
    ratios: Dict[int, float]  # {ingredient_id: ratio_percent}


class OptimizeRequest(BaseModel):
    target_protein: float
    target_fat: float
    target_carbs: float
    target_fiber: float
    target_calories: float
    max_iterations: int = 200
    constraints: Optional[str] = None


class ProcessRecommendRequest(BaseModel):
    recipe_id: int
    stage: Optional[int] = None  # None = all stages


# ─── Endpoints ─────────────────────────────────────────────────────────────

@router.post("/nutrition/analyze")
def analyze_nutrition(body: NutritionAnalyzeRequest):
    """배합비 기반 영양성분 분석"""
    conn = get_db()
    placeholders = ",".join("?" * len(body.ingredient_ids))
    rows = conn.execute(
        f"SELECT * FROM ingredients WHERE id IN ({placeholders})", body.ingredient_ids
    ).fetchall()
    conn.close()
    ingredients = [dict(r) for r in rows]
    return nutrition_agent.analyze(ingredients, body.ratios)


@router.post("/optimize")
def optimize_blend(body: OptimizeRequest):
    """규칙 기반 시뮬레이션으로 최적 배합비 탐색"""
    conn = get_db()
    ingredients = [dict(r) for r in conn.execute("SELECT * FROM ingredients").fetchall()]
    conn.close()

    result = optimization_agent.optimize(
        target=body.model_dump(),
        ingredients=ingredients,
        max_iterations=body.max_iterations,
    )

    # 실험 로그 저장
    conn = get_db()
    import json
    conn.execute("""
        INSERT INTO ml_experiment_logs (model_type, params, metrics, iteration_count)
        VALUES (?, ?, ?, ?)
    """, (
        "rule_based_simulation",
        json.dumps({k: v for k, v in body.model_dump().items() if k != "constraints"}),
        json.dumps({
            "score": result["optimization_score"],
            "confidence": result["confidence_score"],
            "status": result["status"],
        }),
        result["iterations_completed"],
    ))
    conn.commit()
    conn.close()

    return result


@router.post("/process/recommend")
def process_recommend(body: ProcessRecommendRequest):
    """공정 단계별 AI 추천"""
    conn = get_db()
    recipe = conn.execute("SELECT * FROM recipes WHERE id = ?", (body.recipe_id,)).fetchone()
    if not recipe:
        conn.close()
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")

    ing_ids = [
        r["ingredient_id"] for r in
        conn.execute("SELECT ingredient_id FROM recipe_ingredients WHERE recipe_id = ?", (body.recipe_id,)).fetchall()
    ]
    ingredients = []
    if ing_ids:
        ph = ",".join("?" * len(ing_ids))
        ingredients = [dict(r) for r in conn.execute(f"SELECT * FROM ingredients WHERE id IN ({ph})", ing_ids).fetchall()]
    conn.close()

    recipe_dict = dict(recipe)
    if body.stage:
        return process_agent.get_stage_detail(body.stage, recipe_dict, ingredients)
    return process_agent.get_recommendations(recipe_dict, ingredients)


@router.get("/process/stages")
def get_process_stages():
    """14단계 공정 목록 조회"""
    return PROCESS_STAGES


@router.get("/experiments")
def get_experiments(limit: int = 20):
    """MLOps 실험 로그 조회"""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM ml_experiment_logs ORDER BY trained_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    import json
    results = []
    for row in rows:
        r = dict(row)
        try:
            r["params"] = json.loads(r["params"]) if r["params"] else {}
            r["metrics"] = json.loads(r["metrics"]) if r["metrics"] else {}
        except Exception:
            pass
        results.append(r)
    return results
