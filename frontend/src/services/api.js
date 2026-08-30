import axios from "axios";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Attach the employee session token to protected requests.
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("fincontrol_access_token");

    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    return config;
  },
  (error) => Promise.reject(error),
);

// Handle expired/invalid sessions.
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("fincontrol_access_token");
      localStorage.removeItem("fincontrol_employee");
    }

    return Promise.reject(error);
  },
);

// --------------------------------------------------
// Authentication
// --------------------------------------------------

export const authApi = {
  login: (username, password) =>
    api.post("/auth/login", {
      username,
      password,
    }),

  logout: () =>
    api.post("/auth/logout"),
};

// --------------------------------------------------
// Employee Management
// --------------------------------------------------

export const employeeApi = {
  getAll: () =>
    api.get("/employees/razorpay"),

  create: (data) =>
    api.post("/employees/razorpay", data),
};

// --------------------------------------------------
// Exception Cases
// --------------------------------------------------

export const exceptionApi = {
  getAll: () =>
    api.get("/exceptions"),

  getById: (caseId) =>
    api.get(`/exceptions/${caseId}`),

  update: (caseId, data) =>
    api.patch(`/exceptions/${caseId}`, data),

  getAudit: (caseId) =>
    api.get(`/exceptions/${caseId}/audit`),
};

// --------------------------------------------------
// Reconciliation
// --------------------------------------------------

export const reconciliationApi = {
  reconcile: (data) =>
    api.post("/reconcile", data),

  reconcileDatabase: () =>
    api.post("/reconcile/database"),
};

// --------------------------------------------------
// Transaction Ingestion
// --------------------------------------------------

export const transactionApi = {
  ingest: (data) =>
    api.post("/ingest/transactions", data),
};

// --------------------------------------------------
// Settlement Ingestion
// --------------------------------------------------

export const settlementApi = {
  ingest: (data) =>
    api.post("/ingest/settlements", data),
};

// --------------------------------------------------
// Health
// --------------------------------------------------

export const healthApi = {
  check: () =>
    api.get("/health"),
};

export default api;