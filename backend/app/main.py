import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI

from app.config import Settings, get_settings
from app.routes import admin, auth, clans, health, members, sync
from app.services.scheduler import run_schedule


def create_app(settings: Settings, *, demo: bool = False) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI):
        task = None
        if settings.sync_interval_minutes and not demo:
            task = asyncio.create_task(run_schedule(settings))
        try:
            yield
        finally:
            if task:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    api = FastAPI(title=settings.app_name, lifespan=lifespan)
    api.state.demo = demo
    api.dependency_overrides[get_settings] = lambda: settings
    for router in (health.router, auth.router, auth.admin_router, sync.router, clans.router, members.router, admin.router):
        api.include_router(router)
    return api


app = create_app(get_settings())
