import { cleanup, fireEvent, render, screen } from "@testing-library/vue";
import { expect, test, vi } from "vitest";
import App from "./App.vue";

vi.mock("./lib/api", async () => {
  const actual = await vi.importActual<typeof import("./lib/api")>("./lib/api");
  return {
    ...actual,
    analyzeCommunity: vi.fn(),
  };
});

const { analyzeCommunity } = await import("./lib/api");

const baseReport = {
  group: { id: 1, name: "VK Test", screen_name: "vk", photo_100: null },
  period: { from: "2026-04-01", to: "2026-04-10" },
  summary: { total_posts: 1, average_engagement: 7, max_engagement: 7, posts_per_day_avg: 1 },
  top_posts: [{ post_id: 1, date: "2026-04-01", text_preview: "hello", type: "text", likes: 3, comments: 2, reposts: 2, engagement: 7, views: 10, url: "https://vk.com/vk" }],
  content_distribution: [{ type: "text", count: 1, share: 100 }],
  daily_activity: [{ date: "2026-04-01", posts: 1, engagement: 7 }],
  posts: [{ post_id: 1, date: "2026-04-01", text_preview: "hello", type: "text", likes: 3, comments: 2, reposts: 2, engagement: 7, views: 10, url: "https://vk.com/vk" }],
};

function renderApp() {
  render(App, {
    global: {
      stubs: {
        DailyChart: true,
        DistributionChart: true,
      },
    },
  });
}

test("renders live dashboard state", async () => {
  vi.mocked(analyzeCommunity).mockResolvedValueOnce({
    ...baseReport,
    meta: {
      generated_at: "2026-04-17T00:00:00Z",
      cache_hit: false,
      cache_ttl_seconds: 1200,
      vk_requests_used: 2,
      data_source: "vk",
      fallback_reason: null,
      token_status: "valid",
    },
  });

  renderApp();
  expect(screen.getByText(/Введите сообщество и период/i)).toBeInTheDocument();
  await fireEvent.click(screen.getByRole("button", { name: /Запустить Анализ/i }));
  expect(await screen.findByText(/VK Test/i)).toBeInTheDocument();
  expect(screen.queryByLabelText(/Демо-режим/i)).not.toBeInTheDocument();
  expect(screen.getAllByText(/VK data/i).length).toBeGreaterThan(0);
});

test("renders demo banner and dashboard on fallback", async () => {
  cleanup();
  vi.mocked(analyzeCommunity).mockResolvedValueOnce({
    ...baseReport,
    meta: {
      generated_at: "2026-04-17T00:00:00Z",
      cache_hit: false,
      cache_ttl_seconds: 1200,
      vk_requests_used: 1,
      data_source: "demo",
      fallback_reason: "invalid_token",
      token_status: "invalid",
    },
  });

  renderApp();
  await fireEvent.click(screen.getAllByRole("button", { name: /Запустить Анализ/i })[0]);
  expect(await screen.findByText(/VK Test/i)).toBeInTheDocument();
  expect(screen.getByLabelText(/Демо-режим/i)).toBeInTheDocument();
  expect(screen.getAllByText(/Demo data/i).length).toBeGreaterThan(0);
  expect(screen.getByText(/Причина fallback: invalid_token/i)).toBeInTheDocument();
});
