<script setup lang="ts">
import { computed } from "vue";
import { Bar } from "vue-chartjs";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";
import type { AnalyzeResponse } from "../types/report";

ChartJS.register(CategoryScale, LinearScale, BarElement, Legend, Tooltip);

const props = defineProps<{
  report: AnalyzeResponse;
}>();

const data = computed(() => ({
  labels: props.report.daily_activity.map((item) => item.date),
  datasets: [
    {
      label: "Вовлечённость",
      data: props.report.daily_activity.map((item) => item.engagement),
      backgroundColor: "#1d6ef2",
      borderRadius: 10,
    },
  ],
}));

const options = {
  responsive: true,
  maintainAspectRatio: false,
};
</script>

<template>
  <div class="chart-card">
    <div class="chart-header">
      <h3>Динамика активности по дням</h3>
      <p>Сумма лайков, комментариев и репостов по дням.</p>
    </div>
    <div class="chart-frame">
      <Bar :data="data" :options="options" />
    </div>
  </div>
</template>
