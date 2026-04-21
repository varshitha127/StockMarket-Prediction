import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
  headers: { "Content-Type": "application/json" },
});

export function loginRequest(username, password) {
  return api.post("/login", { username, password });
}

export function predictRequest(payload) {
  return api.post("/predict", payload);
}

export function historyRequest() {
  return api.get("/history");
}

export function trainModelRequest() {
  return api.post("/train-model");
}

export default api;
