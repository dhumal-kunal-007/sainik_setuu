import { useEffect, useState, type ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { authenticatedApi, useAuth } from './AuthProvider'
import { Link } from 'react-router-dom'
import { useLanguage } from '../../i18n/LanguageProvider'

function ProtectedRoute({ children, roles }: { children: ReactNode; roles?: string[] }) {
  const { user, loading } = useAuth()
  const { t } = useLanguage()
  if (loading) return <main className="route-loading" aria-live="polite">{t('loading_account')}</main>
  if (!user) return <Navigate to="/login" replace />
  if (roles && !roles.includes(user.role)) return <main className="route-loading" role="alert">{t('role_unavailable')} <Link to="/">{t('return_home')}</Link></main>
  return children
}

function CompletedProfileRoute({ children }: { children: ReactNode }) {
  const { t } = useLanguage()
  const [completed, setCompleted] = useState<boolean | null>(null)
  const [error, setError] = useState('')
  const [retry, setRetry] = useState(0)

  useEffect(() => {
    let active = true
    authenticatedApi<{ data: { profile: { profile_completed: boolean } } }>('/v1/veteran/profile/')
      .then((result) => { if (active) setCompleted(result.data.profile.profile_completed) })
      .catch((requestError: Error) => { if (active) setError(requestError.message) })
    return () => { active = false }
  }, [retry])

  if (error) return <main className="route-loading" role="alert"><p>{error}</p><button className="button button-primary" onClick={() => { setError(''); setCompleted(null); setRetry((current) => current + 1) }}>{t('retry')}</button></main>
  if (completed === null) return <main className="route-loading" aria-live="polite">{t('checking_profile')}</main>
  if (!completed) return <Navigate to="/onboarding" replace />
  return children
}

export { CompletedProfileRoute, ProtectedRoute }
