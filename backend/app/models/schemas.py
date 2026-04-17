from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AnalyzeRequest(BaseModel):
    group: str = Field(..., description="VK numeric id, screen name, or full URL.")
    date_from: date
    date_to: date
    force_refresh: bool = False

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="after")
    def validate_range(self) -> "AnalyzeRequest":
        if self.date_from > self.date_to:
            raise ValueError("date_from must be less than or equal to date_to")
        return self


class GroupInfo(BaseModel):
    id: int
    name: str
    screen_name: str | None = None
    photo_100: str | None = None


class PostMetrics(BaseModel):
    post_id: int
    date: date
    text_preview: str
    type: Literal["text", "photo", "video", "link", "mixed"]
    likes: int
    comments: int
    reposts: int
    engagement: int
    views: int | None = None
    url: str


class DistributionItem(BaseModel):
    type: str
    count: int
    share: float


class DailyActivityItem(BaseModel):
    date: date
    posts: int
    engagement: int


class SummaryMetrics(BaseModel):
    total_posts: int
    average_engagement: float
    max_engagement: int
    posts_per_day_avg: float


class ReportMeta(BaseModel):
    generated_at: datetime
    cache_hit: bool
    cache_ttl_seconds: int
    vk_requests_used: int
    data_source: Literal["vk", "demo"]
    fallback_reason: str | None = None
    token_status: Literal["valid", "missing", "placeholder", "invalid"] | None = None


class AnalyzeResponse(BaseModel):
    group: GroupInfo
    period: dict[str, date]
    summary: SummaryMetrics
    top_posts: list[PostMetrics]
    content_distribution: list[DistributionItem]
    daily_activity: list[DailyActivityItem]
    posts: list[PostMetrics]
    meta: ReportMeta


class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    cache_ttl_seconds: int
    cors_origins: list[str]


class ErrorResponse(BaseModel):
    detail: str
