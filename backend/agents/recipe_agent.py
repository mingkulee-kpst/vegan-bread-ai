from typing import List, Dict, Any, Optional


class RecipeAgent:
    """
    레시피 자동 생성 에이전트
    - 목표 영양값 + 고객 제약 조건 기반 레시피 구성
    - 개발 리드타임 예측
    - 유사 레시피 추천
    """

    def generate(self, request: Dict, ingredients: List[Dict]) -> Dict:
        """레시피 자동 생성"""
        tp = request.get("target_protein", 0)
        tf = request.get("target_fat", 0)
        tcarbs = request.get("target_carbs", 0)
        tfib = request.get("target_fiber", 0)
        tcal = request.get("target_calories", 0)
        constraints = request.get("constraints", "") or ""

        # 제약 조건 파싱
        gluten_free = any(k in constraints for k in ["글루텐프리", "gluten_free", "글루텐"])
        low_sugar = any(k in constraints for k in ["저당", "low_sugar", "설탕없음"])

        # 재료 선택
        selected_blend = self._build_recipe(
            ingredients, tp, tf, tcarbs, tfib, gluten_free, low_sugar
        )

        # 영양성분 계산
        nutrition = self._calc_nutrition(selected_blend, ingredients)

        # 리드타임 예측
        lead_time = self._predict_lead_time(selected_blend, tp, tfib)

        # 레시피 타입 분류
        recipe_type = self._classify_recipe(tp, tf, tcarbs, tfib)

        return {
            "recipe_name": request.get("name", "AI 생성 비건 브레드"),
            "recipe_type": recipe_type,
            "ingredients": selected_blend,
            "predicted_nutrition": nutrition,
            "lead_time": lead_time,
            "process_notes": self._get_process_notes(selected_blend, ingredients),
            "quality_tips": self._get_quality_tips(nutrition, tp, tfib),
            "constraints_applied": {
                "gluten_free": gluten_free,
                "low_sugar": low_sugar,
            },
        }

    def predict_lead_time(self, recipe_id: int, complexity: str = "medium") -> Dict:
        """레시피 ID 기반 리드타임 예측"""
        base = {"simple": 7, "medium": 12, "complex": 18}.get(complexity, 12)
        return {
            "recipe_id": recipe_id,
            "complexity": complexity,
            "estimated_days": base,
            "confidence": 0.82,
            "breakdown": [
                {"phase": "원료 수급/검증",   "days": 2},
                {"phase": "시험 배합",         "days": base - 7},
                {"phase": "시제품 제조",       "days": 2},
                {"phase": "관능/이화학 검사",  "days": 3},
            ],
        }

    # ─── Private ────────────────────────────────────────────────────────

    def _build_recipe(
        self, ingredients, tp, tf, tcarbs, tfib, gluten_free, low_sugar
    ) -> List[Dict]:
        # Categorize
        cats: Dict[str, List] = {}
        for ing in ingredients:
            c = ing.get("category", "기타")
            cats.setdefault(c, []).append(ing)

        result: List[Dict] = []

        # 곡물 베이스
        grains = cats.get("곡물", [])
        if gluten_free:
            grains = [g for g in grains if g.get("name_en") not in ["whole_wheat_flour"]]
        if grains:
            primary = grains[0]
            p_ratio = 48.0 if tp <= 14 else 38.0
            result.append(self._make_item(primary, p_ratio))
            if len(grains) > 1:
                result.append(self._make_item(grains[1], 10.0))

        # 단백질 소재
        if tp > 14:
            proteins = cats.get("단백질", [])
            if proteins:
                p_ratio = min((tp - 14) * 2 + 8, 20)
                result.append(self._make_item(proteins[0], p_ratio))

        # 견과류 베이스 (글루텐프리 + 고지방 목표)
        if gluten_free and tf > 15:
            nuts = cats.get("견과류", [])
            if nuts:
                result.append(self._make_item(nuts[0], 20.0))

        # 유지류
        fats = cats.get("유지", [])
        if fats:
            fat_ratio = min(tf / 2, 10)
            result.append(self._make_item(fats[0], max(fat_ratio, 5)))

        # 감미료
        if not low_sugar:
            sweeteners = cats.get("감미료", [])
            if sweeteners:
                result.append(self._make_item(sweeteners[0], 4.0))

        # 발효제
        for cat in ["발효제", "팽창제"]:
            items = cats.get(cat, [])
            if items:
                result.append(self._make_item(items[0], 1.5))
                break

        # 결합제 (식이섬유 목표 반영)
        binders = cats.get("결합제", [])
        if binders:
            binder_ratio = 2.0 if tfib <= 8 else 3.5
            result.append(self._make_item(binders[0], binder_ratio))

        # 씨앗 (식이섬유 보완)
        if tfib > 8:
            seeds = cats.get("씨앗", [])
            if seeds:
                result.append(self._make_item(seeds[0], 3.0))

        # 물, 소금
        for ing in cats.get("기타", []):
            if ing.get("name_en") == "water":
                result.append(self._make_item(ing, 18.0))
            elif ing.get("name_en") == "salt":
                result.append(self._make_item(ing, 1.5))

        # 정규화
        total = sum(r["ratio_percent"] for r in result)
        if total > 0:
            for r in result:
                r["ratio_percent"] = round(r["ratio_percent"] / total * 100, 2)
                r["weight_g"] = round(r["ratio_percent"] * 10, 1)

        return result

    def _make_item(self, ing: Dict, ratio: float) -> Dict:
        return {
            "ingredient_id": ing["id"],
            "name": ing["name"],
            "category": ing.get("category", ""),
            "ratio_percent": ratio,
            "weight_g": ratio * 10,
        }

    def _calc_nutrition(self, blend: List[Dict], ingredients: List[Dict]) -> Dict:
        keys = ["protein", "fat", "carbs", "fiber", "sugar", "sodium", "calories"]
        total = {k: 0.0 for k in keys}
        ing_map = {i["id"]: i for i in ingredients}
        for item in blend:
            ing = ing_map.get(item["ingredient_id"], {})
            factor = item["ratio_percent"] / 100
            for k in keys:
                total[k] += ing.get(k, 0) * factor
        return {k: round(v, 2) for k, v in total.items()}

    def _predict_lead_time(self, blend: List[Dict], tp: float, tfib: float) -> Dict:
        base = 5
        if len(blend) > 8:
            base += 2
        if tp > 18:
            base += 2
        if tfib > 12:
            base += 1
        return {
            "total_days": base + 5,
            "phases": [
                {"name": "배합 설계",   "days": base,  "status": "planned"},
                {"name": "시제품 제조", "days": 2,     "status": "planned"},
                {"name": "품질 검사",   "days": 3,     "status": "planned"},
            ],
        }

    def _classify_recipe(self, tp, tf, tcarbs, tfib) -> str:
        if tp > 18: return "고단백 비건 브레드"
        if tf > 20: return "케토 비건 브레드"
        if tfib > 12: return "고식이섬유 비건 브레드"
        if tcarbs < 40: return "저탄수 비건 브레드"
        return "표준 비건 브레드"

    def _get_process_notes(self, blend: List[Dict], ingredients: List[Dict]) -> List[str]:
        notes = []
        ing_map = {i["id"]: i for i in ingredients}
        has_yeast = any(ing_map.get(b["ingredient_id"], {}).get("category") == "발효제" for b in blend)
        has_psyllium = any(ing_map.get(b["ingredient_id"], {}).get("name_en") == "psyllium_husk" for b in blend)

        if has_yeast:
            notes.append("드라이이스트 사용 시 활성화 온도 37~40°C 유지 필수")
        if has_psyllium:
            notes.append("사이리움허스크 혼합 후 5분 이상 수화 시간 확보 필요")
        notes.append("1차 발효 60분(27°C 이상), 2차 발효 40분 권장")
        notes.append("베이킹 온도 175~185°C, 내부 온도 93°C 달성 시 완성")
        return notes

    def _get_quality_tips(self, nutrition: Dict, tp: float, tfib: float) -> List[str]:
        tips = []
        diff_p = nutrition.get("protein", 0) - tp
        diff_f = nutrition.get("fiber", 0) - tfib

        if abs(diff_p) > 2:
            direction = "단백질 소재 증량" if diff_p < 0 else "곡물 베이스 증량"
            tips.append(f"단백질 목표 달성을 위해 {direction} 검토 (현재 차이: {diff_p:+.1f}g)")
        if abs(diff_f) > 2:
            direction = "결합제/씨앗류 증량" if diff_f < 0 else "곡물 베이스 증량"
            tips.append(f"식이섬유 목표 달성을 위해 {direction} 검토 (현재 차이: {diff_f:+.1f}g)")
        if not tips:
            tips.append("목표 영양값과 잘 일치합니다. 시제품 제조를 진행하세요.")
        return tips
