import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, setUnauthorizedHandler, tokenStore } from '../api/client'

const AuthContext = createContext(null)
const USER_KEY = 'stockapp_user'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => (tokenStore.get() ? localStorage.getItem(USER_KEY) : null))

  const finish = ({ token, username }) => {
    tokenStore.set(token)
    localStorage.setItem(USER_KEY, username)
    setUser(username)
  }

  const logout = useCallback(() => {
    tokenStore.clear()
    localStorage.removeItem(USER_KEY)
    setUser(null)
  }, [])

  useEffect(() => setUnauthorizedHandler(logout), [logout])

  const value = useMemo(
    () => ({
      user,
      login: async (u, p) => finish(await api.login(u, p)),
      register: async (u, p) => finish(await api.register(u, p)),
      logout,
    }),
    [user, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export const useAuth = () => useContext(AuthContext)
