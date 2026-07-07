<script setup>
defineProps({
  title: {
    type: String,
    default: "暂无数据",
  },
  description: {
    type: String,
    default: "当前条件下还没有可展示的内容。",
  },
});
</script>

<template>
  <div class="empty-box card-panel">
    <strong>{{ title }}</strong>
    <p class="muted">{{ description }}</p>
    <slot />
  </div>
</template>
