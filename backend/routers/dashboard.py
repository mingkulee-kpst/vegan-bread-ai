from fastapi import APIRouter
from database import get_db

router = APIRouter(prefix="/dashboard", tags=["대시보드"])


@router.get("/stats")
def get_stats():
    """메인 대시보드 종합 통계"""
    conn = get_db()

    total_recipes = conn.execute("SELECT COUNT(*) FROM recipes").fetchone()[0]
    approved_recipes = conn.execute("SELECT COUNT(*) FROM recipes WHERE status = 'approved'").fetchone()[0]
    total_ingredients = conn.execute("SELECT COUNT(*) FROM ingredients").fetchone()[0]
    total_clients = conn.execute("SELECT COUNT(*) FROM client_requests").fetchone()[0]
    pending_clients = conn.execute("SELECT COUNT(*) FROM client_requests WHERE status = 'pending'").fetchone()[0]
    total_experiments = conn.execute("SELECT COUNT(*) FROM ml_experiment_logs").fetchone()[0]
    avg_confidence = conn.execute("SELECT AVG(confidence_score) FROM recipes WHERE confidence_score > 0").fetchone()[0]

    # 카테고리별 재료 분포
    cat_rows = conn.execute("""
        SELECT category, COUNT(*) as cnt FROM ingredients GROUP BY category ORDER BY cnt DESC
    """).fetchall()

    # 레시피 상태 분포
    status_rows = conn.execute("""
        SELECT status, COUNT(*) as cnt FROM recipes GROUP BY status
    """).fetchall()

    # 최근 레시피 5개
    recent_recipes = [dict(r) for r in conn.execute("""
        SELECT id, name, status, confidence_score, predicted_lead_time_days, created_at
        FROM recipes ORDER BY created_at DESC LIMIT 5
    """).fetchall()]

    # 최근 실험 로그 5개
    import json
    exp_rows = conn.execute("""
        SELECT * FROM ml_experiment_logs ORDER BY trained_at DESC LIMIT 5
    """).fetchall()
    recent_experiments = []
    for row in exp_rows:
        r = dict(row)
        try:
            r["params"]  = json.loads(r["params"])  if r["params"]  else {}
            r["metrics"] = json.loads(r["metrics"]) if r["metrics"] else {}
        except Exception:
            pass
        recent_experiments.append(r)

    # 평균 영양 프로파일 (승인된 레시피 기준)
    nutrition_avg = conn.execute("""
        SELECT AVG(target_protein) as protein, AVG(target_fat) as fat,
               AVG(target_carbs) as carbs, AVG(target_fiber) as fiber,
               AVG(target_calories) as calories
        FROM recipes WHERE status IN ('approved','ai_generated')
    """).fetchone()

    conn.close()

    return {
        "summary": {
            "total_recipes":    total_recipes,
            "approved_recipes": approved_recipes,
            "total_ingredients": total_ingredients,
            "total_clients":    total_clients,
            "pending_clients":  pending_clients,
            "total_experiments": total_experiments,
            "avg_confidence":   round(avg_confidence or 0, 3),
        },
        "ingredient_categories": [dict(r) for r in cat_rows],
        "recipe_status_dist":    [dict(r) for r in status_rows],
        "recent_recipes":        recent_recipes,
        "recent_experiments":    recent_experiments,
        "avg_nutrition": {
            "protein":  round(nutrition_avg["protein"]  or 0, 1),
            "fat":      round(nutrition_avg["fat"]      or 0, 1),
            "carbs":    round(nutrition_avg["carbs"]    or 0, 1),
            "fiber":    round(nutrition_avg["fiber"]    or 0, 1),
            "calories": round(nutrition_avg["calories"] or 0, 1),
        },
    }


@router.get("/leadtime-chart")
def get_leadtime_chart():
    """레시피 리드타임 차트 데이터"""
    conn = get_db()
    rows = conn.execute("""
        SELECT name, predicted_lead_time_days, confidence_score, status
        FROM recipes ORDER BY created_at DESC LIMIT 10
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.get("/nutrition-radar")
def get_nutrition_radar():
    """영양 레이더 차트 데이터 (목표 vs 실제)"""
    conn = get_db()
    rows = conn.execute("""
        SELECT name, target_protein, target_fat, target_carbs, target_fiber, target_calories, status
        FROM recipes WHERE status IN ('approved','ai_generated')
        ORDER BY created_at DESC LIMIT 5
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]
