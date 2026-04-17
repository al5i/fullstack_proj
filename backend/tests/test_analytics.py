import asyncio
from datetime import date
from fastapi import HTTPException

from app.core.cache import TTLCache
from app.core.config import Settings
from app.models.schemas import AnalyzeRequest
from app.services.analytics import AnalyticsService, build_report, detect_post_type, sanitize_csv_cell
from app.services.demo_provider import DemoDataProvider
from app.services.errors import VKTokenInvalidError


class StubVKClient:
    def __init__(self, token_status: str = "valid", auth_error: bool = False) -> None:
        self.requests_used = 2
        self._token_status = token_status
        self._auth_error = auth_error

    def reset_counter(self) -> None:
        self.requests_used = 0

    def token_status(self) -> str:
        return self._token_status

    def token_fingerprint(self) -> str:
        return f"fingerprint-{self._token_status}"

    async def resolve_group(self, group_input: str) -> dict:
        if self._auth_error:
            raise VKTokenInvalidError("invalid_vk_token")
        self.requests_used += 1
        return {"id": 1, "name": "VK Test", "screen_name": "vk", "photo_100": None}

    async def fetch_wall_posts(self, owner_id: int, date_from: date, date_to: date) -> list[dict]:
        self.requests_used += 1
        return [
            {"id": 10, "date": 1713139200, "text": "=Formula", "owner_id": -1, "likes": {"count": 4}, "comments": {"count": 1}, "reposts": {"count": 2}, "attachments": [{"type": "photo"}]},
            {"id": 11, "date": 1713225600, "text": "Simple text", "owner_id": -1, "likes": {"count": 2}, "comments": {"count": 0}, "reposts": {"count": 0}},
        ]


class StubRateLimitedVKClient(StubVKClient):
    async def resolve_group(self, group_input: str) -> dict:
        raise HTTPException(status_code=429, detail="VK API rate limit")


def test_detect_post_type() -> None:
    assert detect_post_type({"attachments": [{"type": "video"}]}) == "video"
    assert detect_post_type({}) == "text"
    assert detect_post_type({"attachments": [{"type": "photo"}, {"type": "link"}]}) == "mixed"


def test_csv_sanitization() -> None:
    assert sanitize_csv_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert sanitize_csv_cell("safe") == "safe"


def test_analyze_builds_report() -> None:
    settings = Settings()
    service = AnalyticsService(settings=settings, cache=TTLCache(1200), vk_client=StubVKClient(), demo_provider=DemoDataProvider())
    report = asyncio.run(service.analyze(AnalyzeRequest(group="vk", date_from=date(2024, 4, 15), date_to=date(2024, 4, 16))))
    assert report.summary.total_posts == 2
    assert report.meta.data_source == "vk"
    assert report.meta.token_status == "valid"
    assert report.top_posts[0].engagement >= report.top_posts[1].engagement
    assert report.content_distribution[0].count >= 1


def test_build_report_empty() -> None:
    settings = Settings()
    report = build_report({"id": 1, "name": "VK", "screen_name": "vk"}, [], date(2024, 1, 1), date(2024, 1, 2), settings, 0, "demo", "missing_token", "missing")
    assert report.summary.total_posts == 0
    assert report.daily_activity == []


def test_placeholder_token_falls_back_to_demo() -> None:
    settings = Settings()
    service = AnalyticsService(settings=settings, cache=TTLCache(1200), vk_client=StubVKClient(token_status="placeholder"), demo_provider=DemoDataProvider())
    report = asyncio.run(service.analyze(AnalyzeRequest(group="vk", date_from=date(2026, 4, 9), date_to=date(2026, 4, 12))))
    assert report.meta.data_source == "demo"
    assert report.meta.fallback_reason == "placeholder_token"
    assert report.meta.token_status == "placeholder"
    assert report.summary.total_posts > 0


def test_invalid_token_falls_back_to_demo_and_cache_is_source_aware() -> None:
    settings = Settings(vk_service_token="invalid-looking-token")
    cache = TTLCache(1200)
    invalid_client = StubVKClient(auth_error=True)
    demo_service = AnalyticsService(settings=settings, cache=cache, vk_client=invalid_client, demo_provider=DemoDataProvider())
    demo_report = asyncio.run(demo_service.analyze(AnalyzeRequest(group="vk", date_from=date(2026, 4, 9), date_to=date(2026, 4, 12))))
    live_settings = Settings(vk_service_token="another-live-token")
    live_client = StubVKClient()
    live_client.token_fingerprint = lambda: "fingerprint-live"
    live_service = AnalyticsService(settings=live_settings, cache=cache, vk_client=live_client, demo_provider=DemoDataProvider())
    live_report = asyncio.run(live_service.analyze(AnalyzeRequest(group="vk", date_from=date(2026, 4, 9), date_to=date(2026, 4, 12), force_refresh=True)))
    assert demo_report.meta.data_source == "demo"
    assert demo_report.meta.fallback_reason == "invalid_token"
    assert live_report.meta.data_source == "vk"


def test_force_refresh_keeps_demo_mode() -> None:
    settings = Settings()
    service = AnalyticsService(settings=settings, cache=TTLCache(1200), vk_client=StubVKClient(token_status="missing"), demo_provider=DemoDataProvider())
    first = asyncio.run(service.analyze(AnalyzeRequest(group="vk", date_from=date(2026, 4, 9), date_to=date(2026, 4, 12))))
    second = asyncio.run(service.analyze(AnalyzeRequest(group="vk", date_from=date(2026, 4, 9), date_to=date(2026, 4, 12), force_refresh=True)))
    assert first.meta.data_source == "demo"
    assert second.meta.data_source == "demo"
    assert second.meta.fallback_reason == "missing_token"


def test_csv_export_uses_same_demo_report_payload() -> None:
    settings = Settings()
    service = AnalyticsService(settings=settings, cache=TTLCache(1200), vk_client=StubVKClient(token_status="placeholder"), demo_provider=DemoDataProvider())
    report = asyncio.run(service.analyze(AnalyzeRequest(group="vk", date_from=date(2026, 4, 9), date_to=date(2026, 4, 12))))
    csv_payload = service.to_csv(report)
    assert "post_id,date,type,likes,comments,reposts,engagement,views,text_preview,url" in csv_payload
    assert str(report.posts[0].post_id) in csv_payload
    assert report.meta.data_source == "demo"


def test_non_auth_vk_errors_do_not_fallback() -> None:
    settings = Settings(vk_service_token="real-looking-token")
    service = AnalyticsService(settings=settings, cache=TTLCache(1200), vk_client=StubRateLimitedVKClient(), demo_provider=DemoDataProvider())
    try:
        asyncio.run(service.analyze(AnalyzeRequest(group="vk", date_from=date(2026, 4, 9), date_to=date(2026, 4, 12))))
        assert False, "Expected HTTPException"
    except HTTPException as exc:
        assert exc.status_code == 429
