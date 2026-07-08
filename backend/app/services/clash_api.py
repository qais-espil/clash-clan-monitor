from typing import Any
from urllib.parse import quote

import httpx

from app.config import Settings


class ClashApiError(RuntimeError):
    pass


class ClashRoyaleClient:
    def __init__(self, settings: Settings):
        if not settings.clash_royale_api_token:
            raise ClashApiError("CLASH_ROYALE_API_TOKEN is required to call the Clash Royale API.")

        self.base_url = settings.clash_royale_api_base_url.rstrip("/")
        self.headers = {"Authorization": f"Bearer {settings.clash_royale_api_token}"}

    async def get_clan(self, clan_tag: str) -> dict[str, Any]:
        normalized_tag = clan_tag if clan_tag.startswith("#") else f"#{clan_tag}"
        encoded_tag = quote(normalized_tag, safe="")

        async with httpx.AsyncClient(base_url=self.base_url, headers=self.headers, timeout=20) as client:
            response = await client.get(f"/clans/{encoded_tag}")

        if response.status_code >= 400:
            raise ClashApiError(f"Clash Royale API returned {response.status_code}: {response.text}")

        return response.json()
