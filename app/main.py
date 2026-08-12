from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api import router
from app.analysis import router as analysis_router
from app.auth import router as auth_router
from app.cases import router as cases_router
from app.documents import router as documents_router
from app.evidence import router as evidence_router
from app.legal_api import router as legal_router
from app.lifecycle import router as lifecycle_router
from app.modules import router as modules_router
from app.multimodal_api import router as multimodal_router
from app.progress import router as progress_router
from app.skills_admin import router as skills_router
from app.storage import init_db
from app.support import router as support_router
from app.team import router as team_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="我的法律助手", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
app.include_router(legal_router)
app.include_router(auth_router)
app.include_router(lifecycle_router)
app.include_router(modules_router)
app.include_router(multimodal_router)
app.include_router(analysis_router)
app.include_router(cases_router)
app.include_router(evidence_router)
app.include_router(documents_router)
app.include_router(progress_router)
app.include_router(skills_router)
app.include_router(support_router)
app.include_router(team_router)

frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
if frontend_dir.exists():
    @app.get("/", include_in_schema=False)
    def index():
        return FileResponse(frontend_dir / "index.html")

    app.mount(
        "/static",
        StaticFiles(directory=str(frontend_dir)),
        name="static",
    )
