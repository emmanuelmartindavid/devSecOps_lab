export type Severity = 'low' | 'medium' | 'high' | 'critical'
export type Status = 'open' | 'investigating' | 'resolved'
export type User = { id: number; username: string; role: 'admin' | 'analyst' | 'viewer' }
export type Incident = { id: number; title: string; description: string | null; severity: Severity; status: Status; assignee_id: number | null; created_at: string }
export type IncidentEvent = { id: number; actor_id: number; action: string; detail: string; created_at: string }
export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}
export async function api<T>(path: string, token?: string, method = 'GET', body?: unknown, signal?: AbortSignal): Promise<T> {
  const headers = new Headers({ Accept: 'application/json' })
  if (token) headers.set('Authorization', 'Bearer ' + token)
  if (body !== undefined) headers.set('Content-Type', 'application/json')
  const response = await fetch('/api' + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal, cache: 'no-store' })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new ApiError(response.status, typeof error?.detail === 'string' ? error.detail : 'Request failed (' + response.status + ')')
  }
  return response.json() as Promise<T>
}
