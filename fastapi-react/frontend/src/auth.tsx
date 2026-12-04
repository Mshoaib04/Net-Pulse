import { createContext, useCallback, useContext, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { api, ApiError } from './api'
import type { User } from './api'

type Session = { token: string; user: User }
type Auth = {
  session: Session | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  request: <T>(path: string, options?: RequestInit) => Promise<T>
}
const Context = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null)
  const generation = useRef(0)
  const logout = useCallback(() => { generation.current++; setSession(null) }, [])

  const login = async (username: string, password: string) => {
    const current = ++generation.current
    const result = await api<{ access_token: string }>('/auth/login', null, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    })
    const user = await api<User>('/auth/me', result.access_token)
    if (generation.current === current) setSession({ token: result.access_token, user })
  }
  const request = useCallback(async <T,>(path: string, options?: RequestInit): Promise<T> => {
    if (!session) throw new Error('Please sign in.')
    const current = generation.current
    try { return await api<T>(path, session.token, options) }
    catch (error) {
      if (error instanceof ApiError && error.status === 401 && current === generation.current) logout()
      throw error
    }
  }, [session, logout])

  return <Context.Provider value={{ session, login, logout, request }}>{children}</Context.Provider>
}

export function useAuth() {
  const context = useContext(Context)
  if (!context) throw new Error('AuthProvider missing')
  return context
}
