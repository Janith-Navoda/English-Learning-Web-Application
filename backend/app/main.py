from fastapi import FastAPI

from app.exercises import router as exercises_router

from app.scenarios import router as scenarios_router

app = FastAPI(title="English Learning API")
app.include_router(exercises_router)
app.include_router(scenarios_router)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}