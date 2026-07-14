export type TrainingSession = {
  id: number;
  title: string;
  starts_at: string;
  ends_at: string;
  notes: string;
  capacity: number;
  signup_count: number;
  spots_left: number;
};

type ApiErrorPayload = { detail?: string };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!response.ok) {
    const payload = (await response.json().catch(() => ({}))) as ApiErrorPayload;
    throw new Error(payload.detail || "Request failed. Please try again.");
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}


export function fetchSessions(): Promise<TrainingSession[]> {
  return request<TrainingSession[]>("/api/sessions");
}


export function createSignup(sessionId: number, input: { name: string; phone: string }): Promise<{ message: string }> {
  return request(`/api/sessions/${sessionId}/signups`, { method: "POST", body: JSON.stringify(input) });
}

export type AdminSignup = { id: number; session_id: number; name: string; phone: string; attended: boolean; created_at: string };
export type ClubStats = {
  members: { name: string; phone: string; signups: number; attendances: number }[];
  hours: { week: number; month: number; quarter: number; year: number; all_time: number };
};
export type SessionDraft = Pick<TrainingSession, "title" | "starts_at" | "ends_at" | "notes">;

function adminHeaders(token: string): HeadersInit {
  return { Authorization: `Bearer ${token}` };
}

export function adminLogin(input: { username: string; password: string }): Promise<{ access_token: string }> {
  return request("/api/admin/login", { method: "POST", body: JSON.stringify(input) });
}

export function fetchAdminSessions(token: string): Promise<TrainingSession[]> {
  return request("/api/admin/sessions", { headers: adminHeaders(token) });
}

export function createAdminSession(token: string, draft: SessionDraft): Promise<TrainingSession> {
  return request("/api/admin/sessions", { method: "POST", headers: adminHeaders(token), body: JSON.stringify(draft) });
}

export function updateAdminSession(token: string, sessionId: number, draft: Partial<SessionDraft>): Promise<TrainingSession> {
  return request(`/api/admin/sessions/${sessionId}`, { method: "PATCH", headers: adminHeaders(token), body: JSON.stringify(draft) });
}

export function deleteAdminSession(token: string, sessionId: number): Promise<void> {
  return request(`/api/admin/sessions/${sessionId}`, { method: "DELETE", headers: adminHeaders(token) });
}

export function fetchAttendees(token: string, sessionId: number): Promise<AdminSignup[]> {
  return request(`/api/admin/sessions/${sessionId}/signups`, { headers: adminHeaders(token) });
}

export function updateAttendance(token: string, signupId: number, attended: boolean): Promise<AdminSignup> {
  return request(`/api/admin/signups/${signupId}`, { method: "PATCH", headers: adminHeaders(token), body: JSON.stringify({ attended }) });
}

export function fetchStats(token: string): Promise<ClubStats> {
  return request("/api/admin/stats", { headers: adminHeaders(token) });
}
