import axios from 'axios';

export const backendClient = axios.create({
  baseURL: import.meta.env.VITE_BACKEND_URL || 'http://localhost:5001',
});

export const dbClient = axios.create({
  baseURL: import.meta.env.VITE_DB_URL || 'http://localhost:4000',
});

// Add auth token to requests (both clients)
const addAuthToken = (config) => {
  const token = localStorage.getItem('token');
  if (token) {
    // Ensure headers object exists
    if (!config.headers) {
      config.headers = {};
    }
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
};

backendClient.interceptors.request.use(addAuthToken);
dbClient.interceptors.request.use(addAuthToken);

// Don't auto-redirect on 401 (was causing login/dashboard loop). Let components handle errors.
dbClient.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(error)
);
