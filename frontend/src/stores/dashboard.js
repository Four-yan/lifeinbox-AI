import { ref } from "vue";
import { defineStore } from "pinia";

import apiClient from "../api/client";

export const useDashboardStore = defineStore("dashboard", () => {
  const overview = ref(null);
  const loading = ref(false);

  const fetchOverview = async () => {
    loading.value = true;
    try {
      const response = await apiClient.get("/dashboard/overview");
      overview.value = response.data.data;
      return overview.value;
    } finally {
      loading.value = false;
    }
  };

  const clear = () => {
    overview.value = null;
  };

  return {
    overview,
    loading,
    fetchOverview,
    clear,
  };
});
