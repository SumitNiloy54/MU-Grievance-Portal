import os
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware
from backend import crud, models
from backend.database import SessionLocal, engine, run_safe_migrations
from backend.routers import admin, complaints

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "frontend" / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    models.Base.metadata.create_all(bind=engine)
    run_safe_migrations()
    db = SessionLocal()
    try:
        crud.seed_categories(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="MU Grievance Portal",
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SECRET_KEY", "mu-grievance-portal-secret-change-in-prod"),
    same_site="lax",
    https_only=False,
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.include_router(complaints.router)
app.include_router(admin.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}
