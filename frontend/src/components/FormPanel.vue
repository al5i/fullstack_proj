<script setup lang="ts">
import { reactive } from "vue";
import type { AnalyzePayload } from "../types/report";

const emit = defineEmits<{
  submit: [payload: AnalyzePayload];
}>();

const today = new Date().toISOString().slice(0, 10);
const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10);

const form = reactive<AnalyzePayload>({
  group: "vk",
  date_from: weekAgo,
  date_to: today,
  force_refresh: false,
});

function handleSubmit() {
  emit("submit", { ...form });
}

function useDemo() {
  form.group = "vk";
}
</script>

<template>
  <section class="panel hero-panel">
    <div class="hero-copy">
      <p class="eyebrow">VK Community Insights Dashboard</p>
      <h1>Аналитика сообщества VK за выбранный период</h1>
      <p class="hero-text">
        Введите ссылку, короткое имя или numeric ID сообщества. Для быстрого старта можно использовать публичный пример
        <button class="inline-link" type="button" @click="useDemo">vk</button>.
      </p>
      <p class="hero-note">
        Если токен VK не настроен или невалиден, приложение автоматически покажет демонстрационный отчёт, и кнопка запуска всё равно сработает.
      </p>
    </div>

    <form class="form-grid" @submit.prevent="handleSubmit">
      <label>
        <span>Сообщество VK</span>
        <input v-model="form.group" placeholder="https://vk.com/vk или vk" required />
      </label>

      <label>
        <span>Дата от</span>
        <input v-model="form.date_from" type="date" required />
      </label>

      <label>
        <span>Дата до</span>
        <input v-model="form.date_to" type="date" required />
      </label>

      <label class="checkbox-row">
        <input v-model="form.force_refresh" type="checkbox" />
        <span>Игнорировать кэш и обновить данные</span>
      </label>

      <button class="primary-button" type="submit">Запустить Анализ</button>
    </form>
  </section>
</template>
