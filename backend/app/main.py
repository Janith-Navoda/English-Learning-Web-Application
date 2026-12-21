from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.exercises import router as exercises_router
from app.scenarios import router as scenarios_router

app = FastAPI(title="English Learning API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

app.include_router(exercises_router)
app.include_router(scenarios_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}