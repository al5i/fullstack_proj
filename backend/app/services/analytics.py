from __future__ import annotations

import csv
import io
import logging
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from typing import Any

from fastapi import HTTPException, status

from app.core.cache import TTLCache
from app.core.config import Settings
from app.models.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    DailyActivityItem,
    DistributionItem,
    GroupInfo,
    PostMetrics,
    ReportMeta,
    SummaryMetrics,
)
from app.services.demo_provider import DemoDataProvider
from app.services.errors import VKTokenInvalidError
from app.services.vk_client import VKClient, normalize_group_input

logger = logging.getLogger("app.analytics")


class AnalyticsService:
    def __init__(self, settings: Settings, cache: TTLCache, vk_client: VKClient, demo_provider: DemoDataProvider) -> None:
        self.settings = settings
        self.cache = cache
        self.vk_client = vk_client
        self.demo_provider = demo_provider

    async def analyze(self, payload: AnalyzeRequest) -> AnalyzeResponse:
        if (payload.date_to - payload.date_from).days > self.settings.max_range_days:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Date range must not exceed {self.settings.max_range_days} days",
            )

        normalized_group = normalize_group_input(payload.group)
        source_hint, token_status, fallback_reason = self._initial_source_mode()
        cache_key = self._report_cache_key(source_hint, normalized_group, payload.date_from, payload.date_to)
        if not payload.force_refresh:
            cached = self.cache.get(cache_key)
            if cached is not None:
                cached.meta.cache_hit = True
                return cached

        if source_hint == "demo":
            report = self._build_demo_report(payload, token_status=token_status, fallback_reason=fallback_reason)
            self.cache.set(cache_key, report)
            return report

        self.vk_client.reset_counter()
        try:
            group_data = await self.vk_client.resolve_group(normalized_group)
            posts_raw = await self.vk_client.fetch_wall_posts(group_data["id"], payload.date_from, payload.date_to)
            report = build_report(
                group_data,
                posts_raw,
                payload.date_from,
                payload.date_to,
                self.settings,
                self.vk_client.requests_used,
                data_source="vk",
                fallback_reason=None,
                token_status="valid",
            )
            self.cache.set(self._report_cache_key("vk", normalized_group, payload.date_from, payload.date_to), report)
            return report
        except VKTokenInvalidError:
            self.cache.set(self._invalid_token_cache_key(), True)
            logger.warning(
                "demo_fallback_triggered group=%s reason=invalid_token vk_requests=%s",
                normalized_group,
                self.vk_client.requests_used,
            )
            report = self._build_demo_report(payload, token_status="invalid", fallback_reason="invalid_token")
            self.cache.set(self._report_cache_key("demo", normalized_group, payload.date_from, payload.date_to), report)
            return report

    @staticmethod
    def to_csv(report: AnalyzeResponse) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["post_id", "date", "type", "likes", "comments", "reposts", "engagement", "views", "text_preview", "url"])
        for post in report.posts:
            writer.writerow(
                [
                    post.post_id,
                    post.date.isoformat(),
                    post.type,
                    post.likes,
                    post.comments,
                    post.reposts,
                    post.engagement,
                    post.views or "",
                    sanitize_csv_cell(post.text_preview),
                    post.url,
                ]
            )
        return buffer.getvalue()

    def _initial_source_mode(self) -> tuple[str, str, str | None]:
        token_status = self.vk_client.token_status()
        if token_status == "missing":
            return "demo", token_status, "missing_token"
        if token_status == "placeholder":
            return "demo", token_status, "placeholder_token"
        if self.cache.get(self._invalid_token_cache_key()):
            return "demo", "invalid", "invalid_token"
        return "vk", "valid", None

    def _invalid_token_cache_key(self) -> str:
        return f"token-status:{self.vk_client.token_fingerprint()}:invalid"

    @staticmethod
    def _report_cache_key(source: str, group: str, date_from: date, date_to: date) -> str:
        return f"{source}:{group}:{date_from.isoformat()}:{date_to.isoformat()}"

    def _build_demo_report(self, payload: AnalyzeRequest, token_status: str, fallback_reason: str | None) -> AnalyzeResponse:
        posts = [
            post
            for post in self.demo_provider.get_posts()
            if payload.date_from <= datetime.fromtimestamp(post["date"], tz=timezone.utc).date() <= payload.date_to
        ]
        report = build_report(
            self.demo_provider.get_group(),
            posts,
            payload.date_from,
            payload.date_to,
            self.settings,
            self.vk_client.requests_used,
            data_source="demo",
            fallback_reason=fallback_reason,
            token_status=token_status,
        )
        return report


def build_report(
    group_data: dict[str, Any],
    posts_raw: list[dict[str, Any]],
    date_from: date,
    date_to: date,
    settings: Settings,
    vk_requests_used: int,
    data_source: str,
    fallback_reason: str | None,
    token_status: str | None,
) -> AnalyzeResponse:
    posts = [transform_post(group_data.get("screen_name"), item) for item in posts_raw]
    posts.sort(key=lambda item: item.engagement, reverse=True)

    total_posts = len(posts)
    total_engagement = sum(item.engagement for item in posts)
    max_engagement = max((item.engagement for item in posts), default=0)
    distribution_counter = Counter(item.type for item in posts)
    distribution = [
        DistributionItem(
            type=post_type,
            count=count,
            share=round((count / total_posts) * 100, 2) if total_posts else 0.0,
        )
        for post_type, count in sorted(distribution_counter.items())
    ]

    daily_map: dict[date, dict[str, int]] = defaultdict(lambda: {"posts": 0, "engagement": 0})
    for item in posts:
        daily_map[item.date]["posts"] += 1
        daily_map[item.date]["engagement"] += item.engagement
    daily_activity = [
        DailyActivityItem(date=day, posts=values["posts"], engagement=values["engagement"])
        for day, values in sorted(daily_map.items())
    ]

    summary = SummaryMetrics(
        total_posts=total_posts,
        average_engagement=round(total_engagement / total_posts, 2) if total_posts else 0.0,
        max_engagement=max_engagement,
        posts_per_day_avg=round(total_posts / max(1, (date_to - date_from).days + 1), 2),
    )

    return AnalyzeResponse(
        group=GroupInfo(
            id=group_data["id"],
            name=group_data["name"],
            screen_name=group_data.get("screen_name"),
            photo_100=group_data.get("photo_100"),
        ),
        period={"from": date_from, "to": date_to},
        summary=summary,
        top_posts=posts[:5],
        content_distribution=distribution,
        daily_activity=daily_activity,
        posts=posts,
        meta=ReportMeta(
            generated_at=datetime.now(timezone.utc),
            cache_hit=False,
            cache_ttl_seconds=settings.cache_ttl_seconds,
            vk_requests_used=vk_requests_used,
            data_source=data_source,
            fallback_reason=fallback_reason,
            token_status=token_status,
        ),
    )


def transform_post(screen_name: str | None, item: dict[str, Any]) -> PostMetrics:
    likes = item.get("likes", {}).get("count", 0)
    comments = item.get("comments", {}).get("count", 0)
    reposts = item.get("reposts", {}).get("count", 0)
    engagement = likes + comments + reposts
    post_date = datetime.fromtimestamp(item["date"], tz=timezone.utc).date()
    preview = " ".join((item.get("text") or "").split())
    preview = preview[:180] + ("..." if len(preview) > 180 else "")
    post_id = item["id"]
    owner_id = abs(item.get("owner_id", 0))
    screen_segment = screen_name or f"public{owner_id}"
    return PostMetrics(
        post_id=post_id,
        date=post_date,
        text_preview=preview or "Post without text",
        type=detect_post_type(item),
        likes=likes,
        comments=comments,
        reposts=reposts,
        engagement=engagement,
        views=item.get("views", {}).get("count"),
        url=f"https://vk.com/{screen_segment}?w=wall-{owner_id}_{post_id}",
    )


def detect_post_type(item: dict[str, Any]) -> str:
    attachments = item.get("attachments") or []
    types = {attachment.get("type") for attachment in attachments}
    if not attachments:
        return "text"
    normalized = {kind for kind in types if kind in {"photo", "video", "link"}}
    if not normalized:
        return "mixed"
    if len(normalized) == 1:
        return next(iter(normalized))
    return "mixed"


def sanitize_csv_cell(value: str) -> str:
    if value and value[0] in ("=", "+", "-", "@"):
        return f"'{value}"
    return value
