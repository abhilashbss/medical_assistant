from fastapi import FastAPI
from api.visits.routes import router as visits_router
from api.visit_meds import router as visit_meds_router
from api.medications import router as meds_router
from api.routes.attachments import router as attachments_router
from api.visits.models import init_db
import asyncio

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(lifespan=lifespan)
app.include_router(visits_router)
app.include_router(visit_meds_router)
app.include_router(meds_router)
app.include_router(attachments_router)
