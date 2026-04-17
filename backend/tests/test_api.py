from datetime import datetime, timezone
from fastapi import HTTPException

from fastapi.testclient import TestClient

from app.api.routes import get_analytics_service
from app.main import app
from app.models.schemas import AnalyzeResponse, DailyActivityItem, DistributionItem, GroupInfo, PostMetrics, ReportMeta, SummaryMetrics


class StubService:
    def __init__(self, source: str = "demo", fallback_reason: str | None = "invalid_token", cache_hit: bool = False) -> None:
        self.source = source
        self.fallback_reason = fallback_reason
        self.cache_hit = cache_hit

    async def analyze(self, payload):
        return AnalyzeResponse(
            group=GroupInfo(id=1, name="VK Test", screen_name="vk", photo_100=None),
            period={"from": payload.date_from, "to": payload.date_to},
            summary=SummaryMetrics(total_posts=1, average_engagement=7.0, max_engagement=7, posts_per_day_avg=1.0),
            top_posts=[
                PostMetrics(
                    post_id=100,
                    date=payload.date_from,
                    text_preview="Hello",
                    type="text",
                    likes=3,
                    comments=2,
                    reposts=2,
                    engagement=7,
                    views=20,
                    url="https://vk.com/vk",
                )
            ],
            content_distribution=[DistributionItem(type="text", count=1, share=100.0)],
            daily_activity=[DailyActivityItem(date=payload.date_from, posts=1, engagement=7)],
            posts=[
                PostMetrics(
                    post_id=100,
                    date=payload.date_from,
                    text_preview="Hello",
                    type="text",
                    likes=3,
                    comments=2,
                    reposts=2,
                    engagement=7,
                    views=20,
                    url="https://vk.com/vk",
                )
            ],
            meta=ReportMeta(
                generated_at=datetime.now(timezone.utc),
                cache_hit=self.cache_hit,
                cache_ttl_seconds=1200,
                vk_requests_used=2,
                data_source=self.source,
                fallback_reason=self.fallback_reason,
                token_status="invalid" if self.source == "demo" else "valid",
            ),
        )

    def to_csv(self, report):
        return "post_id,date\n100,2026-04-17\n"

class ErrorService:
    async def analyze(self, payload):
        raise HTTPException(status_code=429, detail="VK API rate limit")

    def to_csv(self, report):
        return ""


def build_client(service) -> TestClient:
    app.dependency_overrides[get_analytics_service] = lambda: service
    return TestClient(app)


def test_health() -> None:
    client = build_client(StubService())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze() -> None:
    client = build_client(StubService())
    response = client.post("/analyze", json={"group": "vk", "date_from": "2026-04-01", "date_to": "2026-04-10"})
    assert response.status_code == 200
    assert response.json()["summary"]["total_posts"] == 1
    assert response.json()["meta"]["data_source"] == "demo"
    assert response.json()["meta"]["fallback_reason"] == "invalid_token"
    assert "invalid access_token" not in response.text
    assert response.headers["x-cache"] == "miss"
    assert response.headers["x-vk-requests"] == "2"


def test_report_csv() -> None:
    client = build_client(StubService(cache_hit=True))
    response = client.get("/report/vk?from=2026-04-01&to=2026-04-10&format=csv")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment;" in response.headers["content-disposition"]
    assert response.headers["x-cache"] == "hit"
    assert response.headers["x-vk-requests"] == "2"


def test_non_auth_errors_still_surface() -> None:
    client = build_client(ErrorService())
    response = client.post("/analyze", json={"group": "vk", "date_from": "2026-04-01", "date_to": "2026-04-10"})
    assert response.status_code == 429
