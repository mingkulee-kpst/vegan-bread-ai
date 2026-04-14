from typing import List, Dict, Any, Optional


# 14단계 공정 정의
PROCESS_STAGES = [
    {"stage": 1,  "name": "입고/보관/해동",  "icon": "📦"},
    {"stage": 2,  "name": "계량",            "icon": "⚖️"},
    {"stage": 3,  "name": "혼합",            "icon": "🔄"},
    {"stage": 4,  "name": "1차 발효",        "icon": "🌡️"},
    {"stage": 5,  "name": "성형/패닝",       "icon": "🍞"},
    {"stage": 6,  "name": "2차 발효",        "icon": "⏱️"},
    {"stage": 7,  "name": "가열(베이킹)",    "icon": "🔥"},
    {"stage": 8,  "name": "냉각",            "icon": "❄️"},
    {"stage": 9,  "name": "절단",            "icon": "✂️"},
    {"stage": 10, "name": "내포장",          "icon": "📦"},
    {"stage": 11, "name": "금속검출",        "icon": "🔍"},
    {"stage": 12, "name": "외포장",          "icon": "📫"},
    {"stage": 13, "name": "보관",            "icon": "🏭"},
    {"stage": 14, "name": "출고",            "icon": "🚚"},
]


class ProcessAgent:
    """
    14단계 비건 브레드 제조공정 AI 추천 에이전트
    - 각 공정 단계별 규칙 기반 추천 생성
    - 품질 위험도 평가
    - 이상 감지 알림
    """

    def get_recommendations(self, recipe: Dict, ingredients: List[Dict]) -> List[Dict]:
        """전체 공정 단계별 AI 추천 생성"""
        ing_map = {i["id"]: i for i in ingredients}
        results = []

        for stage_info in PROCESS_STAGES:
            stage_num = stage_info["stage"]
            handler = getattr(self, f"_stage_{stage_num}", self._stage_default)
            rec = handler(recipe, ing_map, stage_info)
            results.append(rec)

        return results

    def get_stage_detail(self, stage: int, recipe: Dict, ingredients: List[Dict]) -> Dict:
        """특정 공정 단계 상세 추천"""
        ing_map = {i["id"]: i for i in ingredients}
        stage_info = next((s for s in PROCESS_STAGES if s["stage"] == stage), None)
        if not stage_info:
            return {"error": f"Stage {stage} not found"}
        handler = getattr(self, f"_stage_{stage}", self._stage_default)
        return handler(recipe, ing_map, stage_info)

    # ─── 공정 단계별 규칙 ─────────────────────────────────────────

    def _stage_1(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "원료 입고 시 비건 인증서 및 알레르기 성분표 비교 확인 필수",
            "냉동 원료(유지류) 해동: 냉장(4°C) 12~24시간 권장 (실온 해동 금지)",
            "사이리움허스크·치아씨드 등 씨앗류 수분흡수 방지 밀폐 보관",
            "완두콩단백질·대두단백질: 개봉 후 습기 차단 필수 (흡습으로 뭉침 발생)",
        ], [
            {"type": "info", "message": "선입선출(FIFO) 원칙 준수 확인"},
            {"type": "info", "message": "보관 온도·습도 기록 유지 필요"},
        ], temperature=None, duration_min=None, quality_score=95)

    def _stage_2(self, recipe, ing_map, info) -> Dict:
        warnings = [
            {"type": "warning", "message": "교차오염 방지: 알레르기 원료(견과류·대두) 별도 계량 구역 지정"},
            {"type": "warning", "message": "계량 정확도: ±2g 이내 허용 (단백질 소재 초과 시 텍스처 변화)"},
        ]
        return self._build(info, "caution", [
            "디지털 저울 정밀도 0.1g 이상 사용 권장",
            "발효제(이스트)는 소금·설탕과 직접 접촉 시 비활성화 → 별도 용기 사용",
            "유지류는 반드시 계량 완료 후 냉장 보관 상태 유지",
            "잔탄검·사이리움허스크 소량 계량 시 정전기 주의",
        ], warnings, temperature=20, duration_min=15, quality_score=88)

    def _stage_3(self, recipe, ing_map, info) -> Dict:
        has_psyllium = any(
            v.get("name_en") == "psyllium_husk"
            for k, v in ing_map.items()
        )
        recs = [
            "건식 재료 먼저 혼합 후 액체류(물, 오일) 순차 투입",
            "혼합 속도: 저속(1단) 2분 → 중속(2단) 5분 권장",
            "이물질 혼입 방지: 믹싱볼 사용 전 육안 검사 실시",
        ]
        if has_psyllium:
            recs.append("사이리움허스크 첨가 후 5분 수화 대기 필수 (겔 형성 확인 후 다음 단계 진행)")
        return self._build(info, "caution", recs, [
            {"type": "warning", "message": "혼합 과도 시 글루텐 구조 파괴 (비건 레시피 특히 주의)"},
            {"type": "info",    "message": "혼합 완료 후 내부 온도 25~27°C 권장"},
        ], temperature=26, duration_min=10, quality_score=85)

    def _stage_4(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "1차 발효 온도: 27~30°C, 상대습도 75~80% 유지",
            "발효 시간: 60~90분 (반죽 부피 1.5~2배 증가 확인)",
            "발효실 온도 편차 ±1°C 이내 관리",
            "드라이이스트 사용 레시피: 펀칭(가스 빼기) 후 1회 추가 발효 가능",
        ], [
            {"type": "info", "message": "완두콩단백질 고함량 레시피는 발효 속도 느림 → +15분 연장 고려"},
            {"type": "warning", "message": "발효 과다 시 과발효 취(알코올향) 발생 주의"},
        ], temperature=28, duration_min=75, quality_score=90)

    def _stage_5(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "성형 전 반죽 온도 22~26°C 확인",
            "분할 중량 오차 ±5g 이내 허용",
            "패닝 간격: 브레드 간 4cm 이상 유지 (팽창 고려)",
            "성형 압력 균일하게 유지 (기포 분포 균일화)",
        ], [
            {"type": "info", "message": "글루텐프리 반죽은 성형 시 끈적임 강함 → 손에 물 묻혀 작업"},
        ], temperature=24, duration_min=20, quality_score=87)

    def _stage_6(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "2차 발효 온도: 35~38°C, 습도 80~85%",
            "발효 시간: 40~60분 (부피 80% 증가 기준)",
            "오버프루핑 방지: 시간보다 외관·탄력 확인 우선",
            "발효 완료 판정: 손가락으로 눌렀을 때 천천히 돌아오면 완성",
        ], [
            {"type": "warning", "message": "고단백(완두콩단백질) 배합 시 2차 발효 탄력 저하 가능 → 추가 시간 필요"},
        ], temperature=37, duration_min=50, quality_score=91)

    def _stage_7(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "caution", [
            "예열 온도: 180~190°C (상하단 5°C 차이 이내)",
            "베이킹 시간: 제품 중량별 조정 (500g 기준 25~30분)",
            "내부 온도 93°C 달성 시 완성 판정",
            "오븐 중심부 온도 균일성 확인 (구역별 배치 로테이션)",
        ], [
            {"type": "warning", "message": "코코넛오일 고함량 레시피: 기름 분리 방지위해 온도 185°C 초과 금지"},
            {"type": "critical", "message": "가열 불충분 시 식중독 위험 → 내부 온도 반드시 93°C 이상 확인"},
        ], temperature=185, duration_min=28, quality_score=93)

    def _stage_8(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "냉각 목표 온도: 실온(20~25°C)까지 자연 냉각",
            "냉각 시간: 최소 60분 (절단 전 내부 온도 35°C 이하 확인)",
            "냉각 랙 사용: 하단 통기 확보 (수분 응결 방지)",
            "급속 냉각 금지 (내부 조직 수축·기공 붕괴 위험)",
        ], [
            {"type": "info", "message": "포장 전 완전 냉각 필수 (내부 증기로 인한 곰팡이 발생 방지)"},
        ], temperature=22, duration_min=60, quality_score=96)

    def _stage_9(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "절단 전 내부 온도 30°C 이하 확인",
            "절단 두께 균일성: ±2mm 이내 (자동 슬라이서 사용 권장)",
            "절단날 위생 소독: 작업 전·중·후 알코올 소독",
            "규격 외 제품(두께 불균일) 별도 분류 처리",
        ], [
            {"type": "info", "message": "씨앗 함량 높은 레시피: 절단날 마모 빠름 → 주기적 교체 확인"},
        ], temperature=28, duration_min=10, quality_score=94)

    def _stage_10(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "caution", [
            "포장 전 외관 검사: 이물질·탄화·변형 육안 확인",
            "포장 환경 온도: 20°C 이하, 습도 60% 이하 유지",
            "질소 충전 포장 권장 (산화 방지, 유통기한 연장)",
            "비건 인증 라벨 부착 확인",
        ], [
            {"type": "warning", "message": "완두콩단백질 함유 제품: 산패 빠름 → 밀봉포장 필수"},
            {"type": "info",    "message": "알레르기 경고 문구 법적 표기 의무 확인"},
        ], temperature=19, duration_min=15, quality_score=89)

    def _stage_11(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "critical", [
            "금속 검출 감도: SUS 1.2mm, Fe 0.8mm 이상 설정",
            "시간당 1회 테스트 샘플(+Fe/-SUS) 통과 확인",
            "경보 발생 시 해당 제품 완전 격리 및 원인 추적",
            "기록 유지: 검출 장비 설정값·테스트 결과 일지 작성",
        ], [
            {"type": "critical", "message": "금속검출 미통과 제품 출하 절대 금지"},
            {"type": "warning",  "message": "씨앗류 사용 레시피: 오감지 가능 → 감도 조정 필요"},
        ], temperature=None, duration_min=5, quality_score=99)

    def _stage_12(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "외포장 박스 인쇄 정보 확인 (제품명·유통기한·영양성분표·원산지)",
            "팔레트 적재 규정 준수 (최대 적재 단수 이내)",
            "바코드/QR코드 스캔 가능 여부 확인",
            "비건 마크 표시 정확성 최종 점검",
        ], [
            {"type": "info", "message": "유통기한 인쇄 오류 시 전량 재작업 필요 → 철저한 이중 확인"},
        ], temperature=20, duration_min=10, quality_score=97)

    def _stage_13(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "상온 제품: 18~22°C, 습도 60% 이하 보관",
            "냉동 제품: -18°C 이하 유지, 온도 이탈 기록",
            "선입선출(FIFO) 원칙 준수",
            "창고 내 이물질·해충 모니터링 (방제 로그 유지)",
        ], [
            {"type": "info", "message": "코코넛오일 함유 제품: 20°C 이상 시 오일 분리 가능 → 냉장 보관"},
        ], temperature=20, duration_min=None, quality_score=95)

    def _stage_14(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", [
            "출고 전 최종 품질 확인서(CoA) 첨부",
            "유통기한 D-3 미만 제품 출고 보류",
            "배송 온도 조건 확인 (냉장/냉동 제품 냉장차 사용)",
            "바코드 스캔 시스템으로 오출고 방지",
        ], [
            {"type": "info",    "message": "고객사 요청 특이사항(알레르기·인증 등) 납품서에 명기"},
            {"type": "warning", "message": "출고 후 클레임 발생 시 보관 샘플로 역추적 가능 체계 유지"},
        ], temperature=None, duration_min=20, quality_score=98)

    def _stage_default(self, recipe, ing_map, info) -> Dict:
        return self._build(info, "normal", ["표준 절차에 따라 진행하세요."], [], None, None, 80)

    def _build(self, info, risk_level, recommendations, alerts, temperature, duration_min, quality_score) -> Dict:
        risk_colors = {
            "normal":   "#10B981",
            "caution":  "#F59E0B",
            "critical": "#EF4444",
        }
        return {
            "stage": info["stage"],
            "name": info["name"],
            "icon": info["icon"],
            "risk_level": risk_level,
            "risk_color": risk_colors.get(risk_level, "#6B7280"),
            "recommendations": recommendations,
            "alerts": alerts,
            "standard_conditions": {
                "temperature": temperature,
                "duration_min": duration_min,
            },
            "quality_score": quality_score,
        }
