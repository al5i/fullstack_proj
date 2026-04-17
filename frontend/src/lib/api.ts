import type { AnalyzePayload, AnalyzeResponse } from "../types/report";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
  });

  if (!response.ok) {
    const data = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(data?.detail || "Request failed");
  }

  return (await response.json()) as T;
}

export function analyzeCommunity(payload: AnalyzePayload): Promise<AnalyzeResponse> {
  return request<AnalyzeResponse>("/analyze", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function buildExportUrl(groupId: number | string, from: string, to: string, format: "json" | "csv"): string {
  const params = new URLSearchParams({ from, to, format });
  return `${API_BASE_URL}/report/${groupId}?${params.toString()}`;
}

