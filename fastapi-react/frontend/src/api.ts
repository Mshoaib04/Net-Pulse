export type User = { username: string; role: 'admin' | 'viewer'; is_active: boolean; created_at: string }

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

export async function api<T>(path: string, token: string | null, options: RequestInit = {}): Promise<T> {
  if (!path.startsWith('/') || path.startsWith('//')) throw new Error('Invalid API path')
  const headers = new Headers(options.headers)
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const response = await fetch('/api' + path, { ...options, headers })
  if (!response.ok) {
    const message = response.status === 401 ? 'Invalid credentials or session expired.'
      : response.status === 403 ? 'You do not have permission for this action.'
      : response.status === 422 ? 'Please check the provided fields.'
      : `Request failed (HTTP ${response.status})`
    throw new ApiError(response.status, message)
  }
  return response.json() as Promise<T>
}
