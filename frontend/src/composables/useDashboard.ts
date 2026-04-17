import { ref } from "vue";
import { analyzeCommunity } from "../lib/api";
import type { AnalyzePayload, AnalyzeResponse } from "../types/report";

export function useDashboard() {
  const report = ref<AnalyzeResponse | null>(null);
  const loading = ref(false);
  const error = ref("");

  async function runAnalysis(payload: AnalyzePayload) {
    loading.value = true;
    error.value = "";
    try {
      report.value = await analyzeCommunity(payload);
    } catch (err) {
      error.value = err instanceof Error ? err.message : "Unexpected error";
    } finally {
      loading.value = false;
    }
  }

  return {
    report,
    loading,
    error,
    runAnalysis,
  };
}
