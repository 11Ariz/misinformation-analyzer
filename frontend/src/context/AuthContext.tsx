import { createContext, useContext, useState, useEffect } from 'react'
import type { ReactNode } from 'react'
import api, { setAccessToken } from '../services/api'

interface User {
  user_id: string
  full_name: string
  email: string
  role: string
  is_verified: boolean
  mfa_enabled: boolean
  organization?: string
}

interface AuthContextType {
  user: User | null
  token: string | null
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  isLoading: boolean
}

const AuthContext = createContext<AuthContextType | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    // Attempt silent refresh via HttpOnly cookie on initial load (access token kept in memory only)
    api.post('/auth/refresh')
      .then(async r => {
        const { access_token } = r.data
        setAccessToken(access_token)
        setToken(access_token)
        const me = await api.get('/auth/me')
        setUser(me.data)
      })
      .catch(() => {
        setAccessToken(null)
        setToken(null)
      })
      .finally(() => setIsLoading(false))
  }, [])

  async function login(email: string, password: string) {
    const r = await api.post('/auth/login', { email, password })
    const { access_token } = r.data
    setAccessToken(access_token)
    setToken(access_token)
    const me = await api.get('/auth/me')
    setUser(me.data)
  }

  async function logout() {
    try {
      await api.post('/auth/logout')
    } catch {
      // ignore
    }
    setAccessToken(null)
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, token, login, logout, isLoading }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
