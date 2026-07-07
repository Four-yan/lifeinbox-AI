<script setup>
import { computed } from "vue";

const props = defineProps({
  items: {
    type: Array,
    default: () => [],
  },
  labelKey: {
    type: String,
    required: true,
  },
  valueKey: {
    type: String,
    required: true,
  },
  color: {
    type: String,
    default: "#2f6fed",
  },
});

const maxValue = computed(() => {
  return props.items.reduce((max, item) => Math.max(max, Number(item[props.valueKey]) || 0), 0) || 1;
});

const normalizedItems = computed(() =>
  props.items.map((item) => ({
    ...item,
    width: `${Math.max(10, ((Number(item[props.valueKey]) || 0) / maxValue.value) * 100)}%`,
  })),
);
</script>

<template>
  <div class="bar-chart">
    <div v-for="item in normalizedItems" :key="`${item[labelKey]}-${item[valueKey]}`" class="bar-row">
      <div class="bar-meta">
        <span>{{ item[labelKey] || "未分类" }}</span>
        <strong>{{ item[valueKey] }}</strong>
      </div>
      <div class="bar-track">
        <div class="bar-fill" :style="{ width: item.width, background: color }"></div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.bar-chart {
  display: grid;
  gap: 12px;
}

.bar-row {
  display: grid;
  gap: 8px;
}

.bar-meta {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.bar-track {
  height: 10px;
  border-radius: 999px;
  background: rgba(23, 50, 77, 0.08);
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  border-radius: inherit;
}
</style>
