<script setup>
defineProps({
  title: {
    type: String,
    required: true,
  },
  extra: {
    type: String,
    default: "",
  },
});
</script>

<template>
  <section class="section-card card-panel">
    <header class="section-card-header">
      <div>
        <h3>{{ title }}</h3>
        <p v-if="extra" class="muted">{{ extra }}</p>
      </div>
      <slot name="header-right" />
    </header>
    <div class="section-card-body">
      <slot />
    </div>
  </section>
</template>

<style scoped>
.section-card {
  padding: 20px;
}

.section-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 18px;
}

.section-card-header h3 {
  margin: 0;
  font-size: 18px;
}

.section-card-header p {
  margin: 6px 0 0;
}

.section-card-body {
  display: grid;
  gap: 14px;
}
</style>
