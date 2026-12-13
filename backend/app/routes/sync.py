from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session

from app.config import Settings, get_settings
from app.database import get_session
from app.models import User
from app.security import require_admin
from app.services.clan_sync import ClanApiClient, SyncInProgress, sync_clan_members
from app.services.clash_api import ClashApiError, ClashRoyaleClient


router = APIRouter(prefix="/sync", tags=["sync"])


class ClanSyncRequest(BaseModel):
    clan_tag: str | None = None


def get_client(settings: Settings = Depends(get_settings)) -> ClanApiClient:
    try:
        return ClashRoyaleClient(settings)
    except ClashApiError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/clan-members")
async def sync_members(
    request: ClanSyncRequest,
    session: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(require_admin),
    client: ClanApiClient = Depends(get_client),
) -> dict[str, int | str]:
    clan_tag = request.clan_tag or settings.default_clan_tag
    if not clan_tag:
        raise HTTPException(status_code=400, detail="Provide clan_tag or configure DEFAULT_CLAN_TAG.")

    try:
        return await sync_clan_members(session, client, clan_tag)
    except SyncInProgress as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ClashApiError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
