<script setup lang="ts">
import { computed, ref } from "vue";
import type { AnalyzeResponse } from "../types/report";

const props = defineProps<{
  report: AnalyzeResponse;
}>();

const sortBy = ref<"engagement" | "date">("engagement");

const sortedPosts = computed(() => {
  return [...props.report.posts].sort((a, b) => {
    if (sortBy.value === "date") {
      return b.date.localeCompare(a.date);
    }
    return b.engagement - a.engagement;
  });
});
</script>

<template>
  <section class="panel">
    <div class="section-heading">
      <div>
        <p class="eyebrow">Posts Table</p>
        <h2>Все посты за период</h2>
      </div>
      <select v-model="sortBy">
        <option value="engagement">Сортировать по вовлечённости</option>
        <option value="date">Сортировать по дате</option>
      </select>
    </div>

    <div class="table-wrapper">
      <table>
        <thead>
          <tr>
            <th>Дата</th>
            <th>Тип</th>
            <th>Лайки</th>
            <th>Комментарии</th>
            <th>Репосты</th>
            <th>Вовлечённость</th>
            <th>Текст</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="post in sortedPosts" :key="post.post_id">
            <td>{{ post.date }}</td>
            <td><span class="tag">{{ post.type }}</span></td>
            <td>{{ post.likes }}</td>
            <td>{{ post.comments }}</td>
            <td>{{ post.reposts }}</td>
            <td>{{ post.engagement }}</td>
            <td>{{ post.text_preview }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
