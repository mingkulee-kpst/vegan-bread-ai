import random
from typing import List, Dict, Any, Optional


class OptimizationAgent:
    """
    규칙 기반 시뮬레이션 최적화 엔진

    Algorithm (Simulated Rule Annealing):
    1. 목표 영양값 기반 카테고리별 재료 선택
    2. 카테고리 규칙으로 초기 배합비 설정
    3. Temperature 감소 방식의 반복적 미세조정 시뮬레이션
    4. 수렴 시 최적 배합비 + 예측 영양 + 리드타임 반환
    """

    CATEGORY_RULES = {
        "곡물":   {"min": 30, "max": 65, "default": 50},
        "견과류": {"min": 0,  "max": 40, "default": 0},
        "단백질": {"min": 0,  "max": 25, "default": 0},
        "유지":   {"min": 3,  "max": 15, "default": 8},
        "감미료": {"min": 2,  "max": 10, "default": 5},
        "발효제": {"min": 1,  "max": 3,  "default": 1.5},
        "팽창제": {"min": 0,  "max": 2,  "default": 1},
        "씨앗":   {"min": 0,  "max": 8,  "default": 2},
        "결합제": {"min": 1,  "max": 5,  "default": 2},
        "풍미":   {"min": 0,  "max": 5,  "default": 0},
        "기능성": {"min": 0,  "max": 3,  "default": 0},
        "기타":   {"min": 10, "max": 25, "default": 15},
    }

    def optimize(self, target: Dict, ingredients: List[Dict], max_iterations: int = 200) -> Dict:
        """
        Args:
            target: {target_protein, target_fat, target_carbs, target_fiber, target_calories}
            ingredients: DB 조회 재료 목록
            max_iterations: 시뮬레이션 반복 횟수
        """
        random.seed(42)
        categorized = self._categorize(ingredients)
        selected = self._select_ingredients(categorized, target)
        blend = self._init_blend(selected, target)
        blend = self._normalize(blend)

        best_blend = dict(blend)
        best_score = self._score(blend, ingredients, target)
        history = []

        for iteration in range(max_iterations):
            new_blend = self._perturb(dict(blend), selected, iteration, max_iterations)
            new_blend = self._apply_rules(new_blend, ingredients)
            new_blend = self._normalize(new_blend)

            new_score = self._score(new_blend, ingredients, target)
            if new_score < best_score:
                best_score = new_score
                best_blend = dict(new_blend)

            blend = new_blend
            if iteration % 20 == 0:
                history.append({"iteration": iteration, "score": round(best_score, 4)})
            if best_score < 0.03:
                break

        final_nutrition = self._calc_nutrition(best_blend, ingredients)
        confidence = round(max(0.0, min(1.0, 1.0 - best_score * 2)), 3)

        result_ingredients = []
        ing_map = {i["id"]: i for i in ingredients}
        for ing_id, ratio in best_blend.items():
            if ratio > 0.5:
                ing = ing_map.get(ing_id)
                if ing:
                    result_ingredients.append({
                        "ingredient_id": ing_id,
                        "name": ing["name"],
                        "category": ing.get("category", ""),
                        "ratio_percent": round(ratio, 2),
                        "weight_g": round(ratio * 10, 1),
                    })
        result_ingredients.sort(key=lambda x: x["ratio_percent"], reverse=True)

        return {
            "optimized_blend": result_ingredients,
            "predicted_nutrition": final_nutrition,
            "confidence_score": confidence,
            "optimization_score": round(best_score, 4),
            "iterations_completed": min(iteration + 1, max_iterations),
            "history": history,
            "lead_time": self._estimate_lead_time(result_ingredients, target),
            "status": "converged" if best_score < 0.03 else "best_found",
        }

    # ─── Private Helpers ───────────────────────────────────────────────────────

    def _categorize(self, ingredients: List[Dict]) -> Dict[str, List[Dict]]:
        cats: Dict[str, List[Dict]] = {}
        for ing in ingredients:
            cat = ing.get("category", "기타")
            cats.setdefault(cat, []).append(ing)
        return cats

    def _select_ingredients(self, categorized: Dict, target: Dict) -> List[Dict]:
        """목표 영양값 기반 재료 선택 규칙"""
        selected: List[Dict] = []
        tp = target.get("target_protein", 0)
        tf = target.get("target_fat", 0)
        tfib = target.get("target_fiber", 0)

        # 곡물 베이스 (2종 선택)
        grains = categorized.get("곡물", [])
        if grains:
            primary = max(grains, key=lambda x: x.get("protein", 0)) if tp > 15 else grains[0]
            selected.append(primary)
            others = [g for g in grains if g["id"] != primary["id"]]
            if others:
                selected.append(others[0])

        # 단백질 소재 (목표 단백질 14% 초과 시)
        if tp > 14:
            proteins = categorized.get("단백질", [])
            if proteins:
                selected.append(max(proteins, key=lambda x: x.get("protein", 0)))

        # 유지류
        fats = categorized.get("유지", [])
        if fats:
            selected.append(max(fats, key=lambda x: x.get("fat", 0)) if tf > 15 else fats[0])

        # 감미료
        sweeteners = categorized.get("감미료", [])
        if sweeteners:
            selected.append(sweeteners[0])

        # 발효제
        for cat in ["발효제", "팽창제"]:
            items = categorized.get(cat, [])
            if items:
                selected.append(items[0])

        # 결합제 (식이섬유 목표 높을 때 우선)
        binders = categorized.get("결합제", [])
        if binders:
            best = max(binders, key=lambda x: x.get("fiber", 0)) if tfib > 8 else binders[0]
            selected.append(best)

        # 씨앗 (식이섬유 목표 >6)
        if tfib > 6:
            seeds = categorized.get("씨앗", [])
            if seeds:
                selected.append(seeds[0])

        # 물, 소금 (기타)
        for ing in categorized.get("기타", []):
            if ing.get("name_en") in ["water", "salt"]:
                selected.append(ing)

        return selected

    def _init_blend(self, selected: List[Dict], target: Dict) -> Dict[int, float]:
        tp = target.get("target_protein", 0)
        tf = target.get("target_fat", 0)
        blend: Dict[int, float] = {}
        rules = self.CATEGORY_RULES
        for ing in selected:
            cat = ing.get("category", "기타")
            rule = rules.get(cat, {"default": 5})
            base = rule["default"]
            if cat == "단백질" and tp > 18:
                base = min(base * 1.5, rule.get("max", 25))
            if cat == "유지" and tf > 20:
                base = min(base * 1.8, rule.get("max", 15))
            blend[ing["id"]] = base
        return blend

    def _perturb(self, blend: Dict, selected: List[Dict], iteration: int, max_iter: int) -> Dict:
        temperature = 1.0 - (iteration / max_iter)
        perturbation = temperature * 6.0
        ids = list(blend.keys())
        if len(ids) < 2:
            return blend
        i1, i2 = random.sample(ids, 2)
        delta = random.uniform(0, perturbation)
        blend[i1] = max(0, blend[i1] - delta)
        blend[i2] = blend[i2] + delta
        return blend

    def _apply_rules(self, blend: Dict, ingredients: List[Dict]) -> Dict:
        ing_map = {i["id"]: i for i in ingredients}
        for ing_id, ratio in blend.items():
            cat = ing_map.get(ing_id, {}).get("category", "기타")
            rule = self.CATEGORY_RULES.get(cat, {})
            blend[ing_id] = max(rule.get("min", 0), min(ratio, rule.get("max", 100)))
        return blend

    def _normalize(self, blend: Dict) -> Dict:
        total = sum(blend.values())
        if total == 0:
            return blend
        return {k: (v / total) * 100 for k, v in blend.items()}

    def _score(self, blend: Dict, ingredients: List[Dict], target: Dict) -> float:
        nutrition = self._calc_nutrition(blend, ingredients)
        score = 0.0
        weights = {"protein": 0.3, "fat": 0.2, "carbs": 0.3, "fiber": 0.2}
        for key, w in weights.items():
            t_val = target.get(f"target_{key}", 0)
            a_val = nutrition.get(key, 0)
            if t_val > 0:
                score += w * abs(a_val - t_val) / t_val
        return score

    def _calc_nutrition(self, blend: Dict, ingredients: List[Dict]) -> Dict:
        keys = ["protein", "fat", "carbs", "fiber", "sugar", "sodium", "calories"]
        total = {k: 0.0 for k in keys}
        ing_map = {i["id"]: i for i in ingredients}
        for ing_id, ratio in blend.items():
            ing = ing_map.get(ing_id, {})
            factor = ratio / 100
            for k in keys:
                total[k] += ing.get(k, 0) * factor
        return {k: round(v, 2) for k, v in total.items()}

    def _estimate_lead_time(self, result_ingredients: List[Dict], target: Dict) -> Dict:
        complexity = len(result_ingredients)
        base = 5
        if complexity > 8:
            base += 3
        if target.get("target_protein", 0) > 18:
            base += 2
        if target.get("target_calories", 0) < 250:
            base += 2

        return {
            "formulation_days": base,
            "testing_days": 3,
            "validation_days": 2,
            "total_days": base + 5,
            "phases": [
                {"name": "초기 배합 개발",   "days": base, "status": "planned"},
                {"name": "시제품 제조",       "days": 2,    "status": "planned"},
                {"name": "영양성분 검사",     "days": 3,    "status": "planned"},
                {"name": "공정 검증 및 승인", "days": 2,    "status": "planned"},
            ],
        }
