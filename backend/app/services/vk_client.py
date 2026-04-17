from __future__ import annotations

import logging
from hashlib import sha256
from datetime import date
from typing import Any
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException, status

from app.core.config import Settings
from app.services.errors import VKTokenInvalidError

logger = logging.getLogger("app.vk")


class VKClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._requests_used = 0

    @property
    def requests_used(self) -> int:
        return self._requests_used

    def reset_counter(self) -> None:
        self._requests_used = 0

    def token_status(self) -> str:
        token = (self.settings.vk_service_token or "").strip()
        if not token:
            return "missing"
        if token == self.settings.vk_placeholder_token:
            return "placeholder"
        return "valid"

    def token_fingerprint(self) -> str:
        token = (self.settings.vk_service_token or "").encode("utf-8")
        return sha256(token).hexdigest()

    async def resolve_group(self, group_input: str) -> dict[str, Any]:
        group_id = normalize_group_input(group_input)
        payload = await self._call(
            "groups.getById",
            {
                "group_id": group_id,
                "fields": "description,members_count,photo_100",
            },
        )
        items = payload.get("groups") or payload.get("response") or []
        if not items:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="VK community not found")
        return items[0]

    async def fetch_wall_posts(self, owner_id: int, date_from: date, date_to: date) -> list[dict[str, Any]]:
        collected: list[dict[str, Any]] = []
        offset = 0
        count = 100
        from_ts = int(date_from.strftime("%s"))
        to_ts = int(date_to.strftime("%s")) + 86399

        while True:
            payload = await self._call(
                "wall.get",
                {
                    "owner_id": -abs(owner_id),
                    "count": count,
                    "offset": offset,
                    "filter": "owner",
                },
            )
            response = payload.get("response", {})
            items = response.get("items", [])
            if not items:
                break
            for item in items:
                post_ts = item.get("date", 0)
                if post_ts < from_ts:
                    return collected
                if from_ts <= post_ts <= to_ts:
                    collected.append(item)
            offset += len(items)
            if len(items) < count:
                break
        return collected

    async def _call(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        self._requests_used += 1
        request_params = {
            **params,
            "access_token": self.settings.vk_service_token,
            "v": self.settings.vk_api_version,
        }
        try:
            async with httpx.AsyncClient(timeout=self.settings.vk_api_timeout_seconds) as client:
                response = await client.get(f"https://api.vk.com/method/{method}", params=request_params)
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            logger.warning("vk_timeout method=%s", method)
            raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="VK API timeout") from exc
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code == 429:
                raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="VK API rate limit") from exc
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="VK API is unavailable") from exc

        payload = response.json()
        if "error" in payload:
            error = payload["error"]
            code = error.get("error_code")
            if code in {4, 5}:
                raise VKTokenInvalidError("invalid_vk_token")
            if code == 6:
                raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="VK API rate limit")
            if code in {100, 113}:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="VK community not found")
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=error.get("error_msg", "VK API error"))
        return payload


def normalize_group_input(group_input: str) -> str:
    value = group_input.strip()
    if not value:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="group must not be empty")

    if value.startswith("http://") or value.startswith("https://"):
        parsed = urlparse(value)
        path_parts = [part for part in parsed.path.split("/") if part]
        if not path_parts:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid VK community URL")
        value = path_parts[-1]

    value = value.removeprefix("club").removeprefix("public").removeprefix("@")
    if not value:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid VK community identifier")
    return value
