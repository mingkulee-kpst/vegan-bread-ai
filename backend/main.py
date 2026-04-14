from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path
import sys

# 현재 디렉토리를 path에 추가
sys.path.insert(0, str(Path(__file__).parent))

from database import init_db
from routers import ingredients, recipes, agents, dashboard, client_requests

# ─── App 초기화 ────────────────────────────────────────────────────────────

app = FastAPI(
    title="AI 비건 브레드 배합비 Agent API",
    description="""
## AI 기반 비건 브레드 식품 영양정보 통합 배합비 AI-Agent

### 주요 기능
- 🧬 **영양성분 분석**: 배합비 기반 실시간 영양 계산 및 등급 평가
- 🤖 **레시피 자동 생성**: 목표 영양값 기반 AI 레시피 생성
- ⚡ **배합비 최적화**: 규칙 기반 시뮬레이션으로 최적 배합비 탐색
- 🏭 **공정 연계**: 14단계 제조공정 AI 추천
- 👥 **고객 요청 관리**: 맞춤형 배합 레시피 생성
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ─── CORS ─────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── 라우터 등록 ───────────────────────────────────────────────────────────

app.include_router(ingredients.router)
app.include_router(recipes.router)
app.include_router(agents.router)
app.include_router(dashboard.router)
app.include_router(client_requests.router)

# ─── Static Files (Frontend) ───────────────────────────────────────────────

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend():
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"message": "AI 비건 브레드 Agent API", "docs": "/docs"}


# ─── 시작 이벤트 ───────────────────────────────────────────────────────────

@app.on_event("startup")
def startup_event():
    print("🌱 데이터베이스 초기화 중...")
    init_db()
    print("✅ AI 비건 브레드 Agent 서버 시작!")
    print("📊 대시보드: http://localhost:8000")
    print("📖 API 문서: http://localhost:8000/docs")


@app.get("/health")
def health_check():
    return {"status": "healthy", "version": "1.0.0", "service": "AI 비건 브레드 Agent"}
