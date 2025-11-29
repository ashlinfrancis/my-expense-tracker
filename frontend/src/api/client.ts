// frontend/src/api/client.ts
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true, // Important for cookies
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to handle 401s (optional but good for auto-logout)
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      // Optionally dispatch a logout action here if we had access to the store
      // For now, we can just let the component handle it or redirect
      // window.location.href = '/login'; // Simple but effective
    }
    return Promise.reject(error);
  }
);

export default apiClient;