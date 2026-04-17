from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query, Response
from fastapi.responses import PlainTextResponse

from app.core.cache import TTLCache
from app.core.config import Settings, get_settings
from app.models.schemas import AnalyzeRequest, AnalyzeResponse, ErrorResponse, HealthResponse
from app.services.analytics import AnalyticsService
from app.services.demo_provider import DemoDataProvider
from app.services.vk_client import VKClient

router = APIRouter(tags=["VK Dashboard"])


def get_cache(settings: Settings = Depends(get_settings)) -> TTLCache:
    if not hasattr(get_cache, "_cache"):
        get_cache._cache = TTLCache(ttl_seconds=settings.cache_ttl_seconds)
    return get_cache._cache


def get_vk_client(settings: Settings = Depends(get_settings)) -> VKClient:
    return VKClient(settings)


def get_demo_provider() -> DemoDataProvider:
    return DemoDataProvider()


def get_analytics_service(
    settings: Settings = Depends(get_settings),
    cache: TTLCache = Depends(get_cache),
    vk_client: VKClient = Depends(get_vk_client),
    demo_provider: DemoDataProvider = Depends(get_demo_provider),
) -> AnalyticsService:
    return AnalyticsService(settings=settings, cache=cache, vk_client=vk_client, demo_provider=demo_provider)


@router.post("/analyze", response_model=AnalyzeResponse, responses={422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}})
async def analyze(
    payload: AnalyzeRequest,
    response: Response,
    service: AnalyticsService = Depends(get_analytics_service),
) -> AnalyzeResponse:
    report = await service.analyze(payload)
    response.headers["X-VK-Requests"] = str(report.meta.vk_requests_used)
    response.headers["X-Cache"] = "hit" if report.meta.cache_hit else "miss"
    return report


@router.get("/report/{group_id}", response_model=AnalyzeResponse, responses={422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}})
async def report(
    group_id: str,
    response: Response,
    service: AnalyticsService = Depends(get_analytics_service),
    date_from: date = Query(..., alias="from"),
    date_to: date = Query(..., alias="to"),
    format: str = Query("json", pattern="^(json|csv)$"),
) -> AnalyzeResponse | PlainTextResponse:
    payload = AnalyzeRequest(group=group_id, date_from=date_from, date_to=date_to)
    report_data = await service.analyze(payload)
    response.headers["X-VK-Requests"] = str(report_data.meta.vk_requests_used)
    response.headers["X-Cache"] = "hit" if report_data.meta.cache_hit else "miss"
    if format == "csv":
        csv_payload = service.to_csv(report_data)
        filename = f"vk-report-{report_data.group.id}-{date_from.isoformat()}-{date_to.isoformat()}.csv"
        return PlainTextResponse(
            csv_payload,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "X-Cache": response.headers["X-Cache"],
                "X-VK-Requests": response.headers["X-VK-Requests"],
            },
        )
    return report_data


@router.get("/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        timestamp=datetime.now(timezone.utc),
        cache_ttl_seconds=settings.cache_ttl_seconds,
        cors_origins=settings.backend_cors_origins,
    )
