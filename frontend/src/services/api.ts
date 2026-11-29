import axios from 'axios'

let inMemoryToken: string | null = null

export function setAccessToken(token: string | null) {
  inMemoryToken = token
  if (token) {
    api.defaults.headers.common['Authorization'] = `Bearer ${token}`
  } else {
    delete api.defaults.headers.common['Authorization']
  }
}

export function getAccessToken(): string | null {
  return inMemoryToken
}

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  withCredentials: true,
  timeout: 15000,
})

export function getErrorMessage(err: any, fallback: string): string {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d: any) => d?.msg || JSON.stringify(d)).join(', ')
  }
  if (err?.code === 'ECONNABORTED') return 'Request timed out — check that the backend server is running'
  if (err?.message === 'Network Error') return 'Cannot reach backend server'
  return fallback
}

api.interceptors.response.use(
  r => r,
  async error => {
    const original = error.config
    if (
      error.response?.status === 401 &&
      !original._retry &&
      !original.url?.includes('/auth/refresh') &&
      !original.url?.includes('/auth/login')
    ) {
      original._retry = true
      try {
        const r = await api.post('/auth/refresh')
        const { access_token } = r.data
        setAccessToken(access_token)
        original.headers['Authorization'] = `Bearer ${access_token}`
        return api(original)
      } catch {
        setAccessToken(null)
      }
    }
    return Promise.reject(error)
  }
)

export default api
