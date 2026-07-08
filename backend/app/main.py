from fastapi import FastAPI

from app.config import get_settings
from app.routes import health, members, sync


settings = get_settings()

app = FastAPI(title=settings.app_name)

app.include_router(health.router)
app.include_router(sync.router)
app.include_router(members.router)
