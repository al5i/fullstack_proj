<script setup lang="ts">
import type { AnalyzeResponse } from "../types/report";

defineProps<{
  report: AnalyzeResponse;
}>();
</script>

<template>
  <section class="panel">
    <div class="section-heading">
      <div>
        <p class="eyebrow">Top Posts</p>
        <h2>Лучшие публикации по вовлечённости</h2>
      </div>
    </div>
    <div class="top-posts-grid">
      <article v-for="post in report.top_posts" :key="post.post_id" class="top-post-card">
        <div class="post-meta">
          <span>{{ post.date }}</span>
          <span class="tag">{{ post.type }}</span>
        </div>
        <strong>{{ post.engagement }} engagement</strong>
        <p>{{ post.text_preview }}</p>
        <a :href="post.url" target="_blank" rel="noreferrer">Открыть пост</a>
      </article>
    </div>
  </section>
</template>

