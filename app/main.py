from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.mcp_server import mcp
from app.routers import api, pages
from app.services.vector_store import get_vector_store


@asynccontextmanager
async def lifespan(_app: FastAPI):
    _app.state.vector_store = get_vector_store()
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="포켓위키",
    description="포켓몬 도감과 벡터 유사도 검색",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
    lifespan=lifespan,
)
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"

if not STATIC_DIR.is_dir():
    raise RuntimeError(f"Static directory not found: {STATIC_DIR}")
if not TEMPLATES_DIR.is_dir():
    raise RuntimeError(f"Templates directory not found: {TEMPLATES_DIR}")

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.include_router(pages.router)
app.include_router(api.router)
app.mount("/mcp", mcp.streamable_http_app())


@app.exception_handler(404)
async def not_found(request: Request, exc):
    if request.url.path.startswith("/api/"):
        from fastapi.responses import JSONResponse

        return JSONResponse(status_code=404, content={"detail": str(exc.detail)})
    templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
    return templates.TemplateResponse(
        request=request,
        name="404.html",
        context={},
        status_code=404,
    )
