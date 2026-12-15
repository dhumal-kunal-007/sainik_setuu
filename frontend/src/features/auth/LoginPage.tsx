import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import { AuthFrame } from './AuthFrame'
import { useAuth } from './AuthProvider'
import { useLanguage } from '../../i18n/LanguageProvider'
import { dashboardForRole, type Role } from './roles'
import './roles.css'

function LoginPage() {
  const { signIn, signOut } = useAuth()
  const { t } = useLanguage()
  const navigate = useNavigate()
  const params = useParams()
  const role = (['veteran', 'recruiter', 'consultant', 'admin'] as string[]).includes(params.role ?? '') ? params.role as Role : null
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSaving(true)
    const form = new FormData(event.currentTarget)
    try {
      const account = await signIn(String(form.get('email') || '').trim(), String(form.get('password') || ''))
      if (role && account.role !== role) {
        await signOut()
        throw new Error(`This account is registered as ${account.role}. Choose the correct sign-in option.`)
      }
      navigate(dashboardForRole(account.role))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('sign_in') + ' failed. Please try again.')
    } finally {
      setSaving(false)
    }
  }

  if (params.role && !role) return <Navigate to="/login" replace />

  return <AuthFrame title={t('welcome_back')} intro={role ? `Sign in to your ${role === 'admin' ? 'administrator' : role} account.` : 'Sign in to your account or choose your role below.'} footer={role === 'admin' ? <>Administrator accounts are created through secure server administration.</> : <>{t('new_to')} <Link to={role && role !== 'veteran' ? `/register/${role}` : '/register'}>{t('create_an_account')}</Link></>}>
    <nav className="role-tabs" aria-label="Choose sign-in role">{(['veteran', 'recruiter', 'consultant', 'admin'] as const).map((item) => <Link key={item} aria-current={role === item ? 'page' : undefined} className={role === item ? 'is-active' : ''} to={`/login/${item}`}>{item === 'admin' ? 'Admin' : item[0].toUpperCase() + item.slice(1)}</Link>)}</nav>
    <form className="auth-form" onSubmit={submit}>
      <label>{t('email')}<input name="email" type="email" autoComplete="email" required placeholder="you@example.com" /></label>
      <label>{t('password')}<input name="password" type="password" autoComplete="current-password" required placeholder={t('your_password')} /></label>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="button button-primary auth-submit" disabled={saving}>{saving ? t('signing_in') : t('sign_in')}</button>
    </form>
  </AuthFrame>
}

export { LoginPage }
