<script setup lang="ts">
import { computed } from "vue";
import { Doughnut } from "vue-chartjs";
import {
  ArcElement,
  Chart as ChartJS,
  Legend,
  Tooltip,
} from "chart.js";
import type { AnalyzeResponse } from "../types/report";

ChartJS.register(ArcElement, Legend, Tooltip);

const props = defineProps<{
  report: AnalyzeResponse;
}>();

const data = computed(() => ({
  labels: props.report.content_distribution.map((item) => item.type),
  datasets: [
    {
      label: "Типы постов",
      data: props.report.content_distribution.map((item) => item.count),
      backgroundColor: ["#1d6ef2", "#f26b1d", "#1dba89", "#f2bf1d", "#8348ff"],
    },
  ],
}));
</script>

<template>
  <div class="chart-card">
    <div class="chart-header">
      <h3>Распределение контента</h3>
      <p>Доли постов по типам: текст, фото, видео, ссылки и смешанный формат.</p>
    </div>
    <div class="chart-frame">
      <Doughnut :data="data" />
    </div>
  </div>
</template>

