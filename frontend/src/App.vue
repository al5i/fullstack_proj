<script setup lang="ts">
import { computed, defineAsyncComponent } from "vue";
import FormPanel from "./components/FormPanel.vue";
import SummaryCards from "./components/SummaryCards.vue";
import TopPosts from "./components/TopPosts.vue";
import PostsTable from "./components/PostsTable.vue";
import { useDashboard } from "./composables/useDashboard";
import { buildExportUrl } from "./lib/api";
import type { AnalyzePayload } from "./types/report";

const DailyChart = defineAsyncComponent(() => import("./components/DailyChart.vue"));
const DistributionChart = defineAsyncComponent(() => import("./components/DistributionChart.vue"));

const { report, loading, error, runAnalysis } = useDashboard();

const exportLinks = computed(() => {
  if (!report.value) {
    return null;
  }
  return {
    json: buildExportUrl(report.value.group.id, report.value.period.from, report.value.period.to, "json"),
    csv: buildExportUrl(report.value.group.id, report.value.period.from, report.value.period.to, "csv"),
  };
});

const sourceLabel = computed(() => {
  if (!report.value) {
    return "";
  }
  return report.value.meta.data_source === "demo" ? "Demo data" : "VK data";
});

function handleSubmit(payload: AnalyzePayload) {
  void runAnalysis(payload);
}
</script>

<template>
  <main class="page-shell">
    <div class="aurora aurora-left"></div>
    <div class="aurora aurora-right"></div>

    <section class="page-content">
      <FormPanel @submit="handleSubmit" />

      <section v-if="loading" class="panel state-panel">
        <h2>Загружаем аналитику…</h2>
        <p>Запрашиваем данные, считаем метрики и готовим отчёт.</p>
      </section>

      <section v-else-if="error" class="panel state-panel error-panel">
        <h2>Не удалось получить отчёт</h2>
        <p>{{ error }}</p>
      </section>

      <section v-else-if="!report" class="panel state-panel">
        <h2>Введите сообщество и период</h2>
        <p>После запуска анализа здесь появятся графики, KPI, топ постов и таблица.</p>
      </section>

      <template v-else>
        <section v-if="report.meta.data_source === 'demo'" class="panel demo-banner" aria-label="Демо-режим">
          <strong>Демо-режим</strong>
          <p>
            Live-данные VK сейчас недоступны из-за токена. Показан демонстрационный отчёт, чтобы кнопка
            «Запустить Анализ» продолжала работать.
          </p>
        </section>

        <section class="panel group-summary">
          <div class="group-heading">
            <img v-if="report.group.photo_100" :src="report.group.photo_100" :alt="report.group.name" />
            <div>
              <p class="eyebrow">Community</p>
              <h2>{{ report.group.name }}</h2>
              <p>@{{ report.group.screen_name }} • {{ report.period.from }} — {{ report.period.to }}</p>
            </div>
          </div>
          <div class="export-actions">
            <span class="source-chip">{{ sourceLabel }}</span>
            <a class="ghost-button" :href="exportLinks?.json" target="_blank" rel="noreferrer">JSON</a>
            <a class="ghost-button" :href="exportLinks?.csv" target="_blank" rel="noreferrer">CSV</a>
          </div>
        </section>

        <SummaryCards :report="report" />

        <section class="chart-grid">
          <DailyChart :report="report" />
          <DistributionChart :report="report" />
        </section>

        <TopPosts :report="report" />
        <PostsTable :report="report" />

        <section class="panel footer-meta">
          <p>Источник данных: {{ sourceLabel }}</p>
          <p>Кэш: {{ report.meta.cache_hit ? "cache hit" : "cache miss" }}</p>
          <p>Запросов к VK API: {{ report.meta.vk_requests_used }}</p>
          <p v-if="report.meta.fallback_reason">Причина fallback: {{ report.meta.fallback_reason }}</p>
          <p>Сгенерировано: {{ new Date(report.meta.generated_at).toLocaleString("ru-RU") }}</p>
        </section>
      </template>
    </section>
  </main>
</template>
