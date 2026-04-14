from typing import List, Dict, Any, Optional


class NutritionAgent:
    """영양성분 상관관계 분석 및 추천 에이전트"""

    # 비건 브레드 한국 영양 기준값 (100g당)
    REFERENCE_VALUES = {
        "protein": 12.0,
        "fat": 8.0,
        "carbs": 60.0,
        "fiber": 8.0,
        "calories": 280.0,
    }

    def analyze(self, ingredients: List[Dict], ratios: Dict[int, float]) -> Dict:
        """주어진 배합비로 영양성분 계산 및 분석"""
        nutrition = self._calc_nutrition(ingredients, ratios)
        score = self._calc_score(nutrition)
        correlations = self._analyze_correlations(ingredients, ratios, nutrition)
        recommendations = self._generate_recommendations(nutrition)
        return {
            "calculated_nutrition": nutrition,
            "nutrition_score": score,
            "grade": self._get_grade(score),
            "correlations": correlations,
            "recommendations": recommendations,
        }

    def _calc_nutrition(self, ingredients: List[Dict], ratios: Dict[int, float]) -> Dict:
        keys = ["protein", "fat", "carbs", "fiber", "sugar", "sodium", "calories"]
        total = {k: 0.0 for k in keys}
        for ing in ingredients:
            ratio = ratios.get(ing["id"], 0) / 100
            for k in keys:
                total[k] += ing.get(k, 0) * ratio
        return {k: round(v, 2) for k, v in total.items()}

    def _calc_score(self, nutrition: Dict) -> float:
        ref = self.REFERENCE_VALUES
        score = 100.0
        for key in ["protein", "fat", "carbs", "fiber"]:
            if ref.get(key, 0) > 0:
                dev = abs(nutrition.get(key, 0) - ref[key]) / ref[key]
                score -= min(dev * 20, 25)
        return max(round(score, 1), 0)

    def _analyze_correlations(self, ingredients: List[Dict], ratios: Dict[int, float], nutrition: Dict) -> List[Dict]:
        correlations = []
        high_protein_ids = [i["id"] for i in ingredients if i.get("protein", 0) > 40]
        high_fiber_ids = [i["id"] for i in ingredients if i.get("fiber", 0) > 20]
        has_protein = any(ratios.get(pid, 0) > 5 for pid in high_protein_ids)
        has_fiber = any(ratios.get(fid, 0) > 2 for fid in high_fiber_ids)

        if has_protein and has_fiber:
            correlations.append({
                "type": "positive",
                "factor": "단백질-식이섬유 시너지",
                "description": "고단백 소재 + 고식이섬유 소재 조합으로 포만감·혈당조절 효과 상승",
                "impact": "+15%",
            })
        fat_ings = [i for i in ingredients if i.get("fat", 0) > 50 and ratios.get(i["id"], 0) > 5]
        if fat_ings:
            correlations.append({
                "type": "info",
                "factor": "지용성 영양소 흡수율 향상",
                "description": f"{fat_ings[0]['name']} 포함으로 지용성 비타민(A,D,E,K) 흡수율 향상 기대",
                "impact": "+10%",
            })
        simple_sugar = sum(ratios.get(i["id"], 0) for i in ingredients if i.get("sugar", 0) > 30)
        if simple_sugar > 10:
            correlations.append({
                "type": "warning",
                "factor": "혈당지수(GI) 주의",
                "description": "단순당 비율 높음. 혈당 상승 가능성 → 식이섬유 증량 검토 권장",
                "impact": "GI 상승",
            })
        if not correlations:
            correlations.append({
                "type": "info",
                "factor": "표준 영양 구성",
                "description": "현 배합비는 표준 비건 브레드 영양 기준 범위 내",
                "impact": "±0%",
            })
        return correlations

    def _generate_recommendations(self, nutrition: Dict) -> List[str]:
        recs = []
        if nutrition.get("protein", 0) < 10:
            recs.append("단백질 10g 미만 → 완두콩단백질·햄프시드단백질 5~10% 추가 권장")
        if nutrition.get("fiber", 0) < 5:
            recs.append("식이섬유 5g 미만 → 사이리움허스크·치아씨드 추가 권장")
        if nutrition.get("sodium", 0) > 500:
            recs.append("나트륨 과다(>500mg) → 소금 사용량 재검토 필요")
        if nutrition.get("fat", 0) > 25:
            recs.append("지방 25% 초과 → 저지방 목표 시 오일류 비율 감소 검토")
        if nutrition.get("calories", 0) > 400:
            recs.append("칼로리 400kcal 초과 → 저칼로리 대체 소재 검토")
        if not recs:
            recs.append("균형잡힌 비건 브레드 영양 프로파일입니다. 현재 배합비 유지 권장.")
        return recs

    def _get_grade(self, score: float) -> str:
        if score >= 85: return "A"
        if score >= 70: return "B"
        if score >= 55: return "C"
        if score >= 40: return "D"
        return "F"
