export type ReportMeta = {
  generated_at: string;
  cache_hit: boolean;
  cache_ttl_seconds: number;
  vk_requests_used: number;
  data_source: "vk" | "demo";
  fallback_reason?: string | null;
  token_status?: "valid" | "missing" | "placeholder" | "invalid" | null;
};

export type GroupInfo = {
  id: number;
  name: string;
  screen_name?: string | null;
  photo_100?: string | null;
};

export type SummaryMetrics = {
  total_posts: number;
  average_engagement: number;
  max_engagement: number;
  posts_per_day_avg: number;
};

export type PostMetrics = {
  post_id: number;
  date: string;
  text_preview: string;
  type: "text" | "photo" | "video" | "link" | "mixed";
  likes: number;
  comments: number;
  reposts: number;
  engagement: number;
  views?: number | null;
  url: string;
};

export type DistributionItem = {
  type: string;
  count: number;
  share: number;
};

export type DailyActivityItem = {
  date: string;
  posts: number;
  engagement: number;
};

export type AnalyzeResponse = {
  group: GroupInfo;
  period: { from: string; to: string };
  summary: SummaryMetrics;
  top_posts: PostMetrics[];
  content_distribution: DistributionItem[];
  daily_activity: DailyActivityItem[];
  posts: PostMetrics[];
  meta: ReportMeta;
};

export type AnalyzePayload = {
  group: string;
  date_from: string;
  date_to: string;
  force_refresh?: boolean;
};
