import { reactive, ref } from "vue";
import { defineStore } from "pinia";

import apiClient from "../api/client";
import { cleanParams } from "../utils/params";

export const useInboxStore = defineStore("inbox", () => {
  const items = ref([]);
  const total = ref(0);
  const page = ref(1);
  const pageSize = ref(10);
  const loading = ref(false);
  const currentItem = ref(null);
  const aiResult = ref(null);
  const attachments = ref([]);
  const aiJobs = ref([]);
  const filters = reactive({
    keyword: "",
    item_type: null,
    status: null,
    priority: null,
  });

  const fetchItems = async (overrides = {}) => {
    loading.value = true;
    try {
      const params = cleanParams({
        keyword: overrides.keyword ?? filters.keyword ?? undefined,
        item_type: overrides.item_type ?? filters.item_type ?? undefined,
        status: overrides.status ?? filters.status ?? undefined,
        priority: overrides.priority ?? filters.priority ?? undefined,
        page: overrides.page ?? page.value,
        page_size: overrides.page_size ?? pageSize.value,
      });
      const response = await apiClient.get("/inbox/items", { params });
      items.value = response.data.data.items;
      total.value = response.data.data.total;
      page.value = response.data.data.page;
      pageSize.value = response.data.data.page_size;
      return response.data.data;
    } finally {
      loading.value = false;
    }
  };

  const fetchItemDetail = async (itemId) => {
    const response = await apiClient.get(`/inbox/items/${itemId}`);
    currentItem.value = response.data.data;
    return currentItem.value;
  };

  const createItem = async (payload) => {
    const response = await apiClient.post("/inbox/items", payload);
    return response.data.data;
  };

  const updateItem = async (itemId, payload) => {
    const response = await apiClient.put(`/inbox/items/${itemId}`, payload);
    if (currentItem.value?.id === itemId) {
      currentItem.value = response.data.data;
    }
    return response.data.data;
  };

  const archiveItem = async (itemId) => {
    const response = await apiClient.post(`/inbox/items/${itemId}/archive`);
    return response.data.data;
  };

  const deleteItem = async (itemId) => {
    await apiClient.delete(`/inbox/items/${itemId}`);
  };

  const fetchAIResult = async (itemId) => {
    try {
      const response = await apiClient.get(`/ai/items/${itemId}/result`, { suppressErrorMessage: true });
      aiResult.value = response.data.data;
      return aiResult.value;
    } catch (error) {
      aiResult.value = null;
      if (error.response?.status === 404) {
        return null;
      }
      throw error;
    }
  };

  const enqueueAnalysis = async (itemId, config = {}) => {
    const response = await apiClient.post(`/ai/items/${itemId}/analyze-async`, null, config);
    return response.data.data;
  };

  const fetchJobs = async (itemId) => {
    const response = await apiClient.get("/ai/jobs", { params: { item_id: itemId } });
    aiJobs.value = response.data.data;
    return aiJobs.value;
  };

  const fetchAttachments = async (itemId) => {
    const response = await apiClient.get(`/inbox/items/${itemId}/attachments`);
    attachments.value = response.data.data;
    return attachments.value;
  };

  const uploadAttachment = async (itemId, file) => {
    const formData = new FormData();
    formData.append("file", file);
    const response = await apiClient.post(`/inbox/items/${itemId}/attachments`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return response.data.data;
  };

  const deleteAttachment = async (attachmentId) => {
    await apiClient.delete(`/attachments/${attachmentId}`);
  };

  const clearDetailState = () => {
    currentItem.value = null;
    aiResult.value = null;
    attachments.value = [];
    aiJobs.value = [];
  };

  return {
    items,
    total,
    page,
    pageSize,
    loading,
    currentItem,
    aiResult,
    attachments,
    aiJobs,
    filters,
    fetchItems,
    fetchItemDetail,
    createItem,
    updateItem,
    archiveItem,
    deleteItem,
    fetchAIResult,
    enqueueAnalysis,
    fetchJobs,
    fetchAttachments,
    uploadAttachment,
    deleteAttachment,
    clearDetailState,
  };
});
