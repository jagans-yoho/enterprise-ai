from fastapi import FastAPI
from src.api.webhooks import router as webhook_router
from src.api.day3_routes import router as day3_router
from src.api.day4_routes import router as day4_router

app = FastAPI(title="Multi-Tenant Enterprise AI Operations Platform")

app.include_router(webhook_router)
app.include_router(day3_router)
app.include_router(day4_router)


@app.get("/health")
def health_check():
    return {"status": "ok"}