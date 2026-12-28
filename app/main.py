import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.tickets import router as tickets_router
from app.core.config import get_settings
from app.tickets.models import Base, engine

settings = get_settings()
logging.basicConfig(
    level=settings.log_level,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("opspilot")



@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # create tables if they do not exist
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(tickets_router)


@app.get("/health")
def health() -> dict[str, str]:
    logger.info("Health check requested")
    return {"status": "ok", "environment": settings.environment}
