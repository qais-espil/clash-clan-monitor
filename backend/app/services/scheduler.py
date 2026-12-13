import asyncio
import logging

from sqlmodel import Session

from app.config import Settings
from app.database import engine
from app.services.clan_sync import SyncInProgress, sync_clan_members
from app.services.clash_api import ClashApiError, ClashRoyaleClient

logger = logging.getLogger("uvicorn.error")


async def run_schedule(settings: Settings) -> None:
    if not settings.default_clan_tag:
        logger.error("Scheduled sync disabled. Set DEFAULT_CLAN_TAG.")
        return

    while True:
        try:
            with Session(engine) as session:
                result = await sync_clan_members(
                    session, ClashRoyaleClient(settings), settings.default_clan_tag
                )
                logger.info("Scheduled clan sync completed: %s", result)
        except (ClashApiError, SyncInProgress) as exc:
            logger.warning("Scheduled sync skipped: %s", exc)
        except Exception:
            # One failed transaction must not disable later syncs.
            logger.exception("Scheduled sync failed")
        await asyncio.sleep(settings.sync_interval_minutes * 60)
