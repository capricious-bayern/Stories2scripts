"""FastAPI application entry point."""
import uuid
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.db.base import init_db
from app.errors import AppError
from app.schemas.common import ApiResponse
from app.api import projects, chapters, analysis, script, visual, tasks, schema, settings
from pathlib import Path


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    # 自动创建演示项目（已存在则跳过）
    try:
        from app.seed import seed as run_seed
        await run_seed()
    except Exception as e:
        print(f"[seed] 初始化演示数据失败（可忽略）: {e}")
    yield


app = FastAPI(
    title="Novel2Script AI",
    description="AI-powered novel to script conversion tool",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS (dev — allow all)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Exception handlers ────────────────────────────────────────────────────
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content=ApiResponse.fail(
            exc.code, exc.message, exc.details, exc.retryable
        ).model_dump(),
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content=ApiResponse.fail(
            "INTERNAL_ERROR", "An unexpected error occurred", retryable=True
        ).model_dump(),
    )


# ── Middleware: requestId ─────────────────────────────────────────────────
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = f"req_{uuid.uuid4().hex[:12]}"
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    # 开发期禁止前端 HTML/JS 缓存，保证每次拉最新
    if any(request.url.path.endswith(ext) for ext in (".html", ".js")) or request.url.path == "/":
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


# ── Routes ────────────────────────────────────────────────────────────────
app.include_router(projects.router)
app.include_router(chapters.router)
app.include_router(analysis.router)
app.include_router(script.router)
app.include_router(visual.router)
app.include_router(tasks.router)
app.include_router(schema.router)
app.include_router(settings.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "Novel2Script AI"}


# ── Static frontend ───────────────────────────────────────────────────────
frontend_dir = Path(__file__).parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
