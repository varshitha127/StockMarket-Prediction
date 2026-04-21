import { Navigate, Outlet } from "react-router-dom";

const AUTH_KEY = "stockAppAuth";

export function isAuthenticated() {
  return localStorage.getItem(AUTH_KEY) === "true";
}

export function setAuthenticated(value) {
  if (value) localStorage.setItem(AUTH_KEY, "true");
  else localStorage.removeItem(AUTH_KEY);
}

export default function ProtectedRoute() {
  if (!isAuthenticated()) {
    return <Navigate to="/" replace />;
  }
  return <Outlet />;
}
