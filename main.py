from fastapi import FastAPI
from api.visits.routes import router as visits_router
from api.visits.models import init_db
import asyncio

app = FastAPI()
app.include_router(visits_router)

@app.on_event("startup")
async def startup_event():
    await init_db()
