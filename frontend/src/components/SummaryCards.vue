<script setup lang="ts">
import type { AnalyzeResponse } from "../types/report";

defineProps<{
  report: AnalyzeResponse;
}>();
</script>

<template>
  <section class="summary-grid">
    <article class="metric-card">
      <span>Постов за период</span>
      <strong>{{ report.summary.total_posts }}</strong>
    </article>
    <article class="metric-card">
      <span>Средняя вовлечённость</span>
      <strong>{{ report.summary.average_engagement }}</strong>
    </article>
    <article class="metric-card">
      <span>Максимальная вовлечённость</span>
      <strong>{{ report.summary.max_engagement }}</strong>
    </article>
    <article class="metric-card">
      <span>Постов в день</span>
      <strong>{{ report.summary.posts_per_day_avg }}</strong>
    </article>
  </section>
</template>
