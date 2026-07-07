import { computed, ref } from "vue";
import { defineStore } from "pinia";

import apiClient from "../api/client";

const TOKEN_KEY = "lifeinbox-token";

export const useAuthStore = defineStore("auth", () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || "");
  const currentUser = ref(null);
  const initialized = ref(false);
  const loading = ref(false);

  const isAuthenticated = computed(() => Boolean(token.value));

  const setToken = (value) => {
    token.value = value;
    if (value) {
      localStorage.setItem(TOKEN_KEY, value);
    } else {
      localStorage.removeItem(TOKEN_KEY);
    }
  };

  const clearAuth = () => {
    setToken("");
    currentUser.value = null;
    initialized.value = true;
  };

  const fetchCurrentUser = async () => {
    if (!token.value) {
      clearAuth();
      return null;
    }
    try {
      const response = await apiClient.get("/auth/me", { suppressErrorMessage: true });
      currentUser.value = response.data.data;
      initialized.value = true;
      return currentUser.value;
    } catch (error) {
      clearAuth();
      throw error;
    }
  };

  const login = async (payload) => {
    loading.value = true;
    try {
      const response = await apiClient.post("/auth/login", payload, { suppressErrorMessage: true });
      setToken(response.data.data.access_token);
      await fetchCurrentUser();
      return response.data.data;
    } finally {
      loading.value = false;
    }
  };

  const register = async (payload) => {
    loading.value = true;
    try {
      const response = await apiClient.post("/auth/register", payload, { suppressErrorMessage: true });
      return response.data.data;
    } finally {
      loading.value = false;
    }
  };

  const restoreSession = async () => {
    if (initialized.value) {
      return;
    }
    if (!token.value) {
      initialized.value = true;
      return;
    }
    try {
      await fetchCurrentUser();
    } catch {
      clearAuth();
    }
  };

  const logout = () => {
    clearAuth();
  };

  return {
    token,
    currentUser,
    initialized,
    loading,
    isAuthenticated,
    setToken,
    clearAuth,
    fetchCurrentUser,
    login,
    register,
    restoreSession,
    logout,
  };
});
