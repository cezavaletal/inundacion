/**
 * Cliente HTTP tipado para conectar el Frontend con los servicios REST de FastAPI.
 * Gestiona automáticamente el token JWT y la descarga de archivos binarios (PDF, DOCX, XLSX).
 */

const API_BASE = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export interface AuthUser {
  id: number;
  username: string;
  email: string;
  full_name: string;
  institution: string;
  role: string;
  role_key: string;
  permissions: string[];
  last_login_at?: string | null;
}

export function getStoredToken(): string | null {
  return localStorage.getItem("sipgi_jwt_token");
}

export function setStoredSession(token: string, user: AuthUser): void {
  localStorage.setItem("sipgi_jwt_token", token);
  localStorage.setItem("sipgi_auth_user", JSON.stringify(user));
}

export function clearStoredSession(): void {
  localStorage.removeItem("sipgi_jwt_token");
  localStorage.removeItem("sipgi_auth_user");
}

export function getStoredUser(): AuthUser | null {
  const raw = localStorage.getItem("sipgi_auth_user");
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export async function apiRequest<T = any>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errDetail = `Error HTTP ${response.status}`;
    try {
      const errJson = await response.json();
      if (errJson.detail) errDetail = String(errJson.detail);
    } catch {
      // ignore
    }
    throw new Error(errDetail);
  }

  return response.json() as Promise<T>;
}

export async function downloadReportBinary(
  reportCode: string,
  format: "pdf" | "docx" | "xlsx"
): Promise<void> {
  const token = getStoredToken();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(
    `${API_BASE}/reports/${encodeURIComponent(reportCode)}/download/${format}`,
    { headers }
  );
  if (!response.ok) {
    throw new Error(`No se pudo descargar el reporte (${response.status})`);
  }

  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${reportCode}.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}

