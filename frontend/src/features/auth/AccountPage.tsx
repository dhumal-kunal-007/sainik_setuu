import { Navigate } from 'react-router-dom'
import { useAuth } from './AuthProvider'
import { dashboardForRole } from './roles'

function AccountPage() {
  const { user } = useAuth()
  if (!user) return null
  const destination = dashboardForRole(user.role)
  return destination === '/account' ? <main className="route-loading" role="alert">This account role does not have a dashboard.</main> : <Navigate to={destination} replace />
}

export { AccountPage }
