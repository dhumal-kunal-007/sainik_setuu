import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router-dom'
import { AuthFrame } from './AuthFrame'
import { useAuth } from './AuthProvider'
import { useLanguage } from '../../i18n/LanguageProvider'
import { dashboardForRole, type PublicRole } from './roles'
import './roles.css'

function RegisterPage() {
  const { register } = useAuth()
  const { t } = useLanguage()
  const navigate = useNavigate()
  const params = useParams()
  const role: PublicRole = params.role === 'recruiter' || params.role === 'consultant' ? params.role : 'veteran'
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError('')
    setSaving(true)
    const form = new FormData(event.currentTarget)
    try {
      const account = await register({
        display_name: String(form.get('display_name') || '').trim(),
        email: String(form.get('email') || '').trim(),
        phone_number: String(form.get('phone_number') || '').trim(),
        password: String(form.get('password') || ''),
      }, role)
      navigate(dashboardForRole(account.role))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('creating_account'))
    } finally {
      setSaving(false)
    }
  }

  if (params.role && !['veteran', 'recruiter', 'consultant'].includes(params.role)) return <Navigate to={params.role === 'admin' ? '/login/admin' : '/register'} replace />

  return <AuthFrame title={role === 'veteran' ? t('lets_start') : `Create a ${role} account.`} intro={role === 'veteran' ? t('create_account_intro') : `Set up your ${role} workspace.`} footer={<>{t('already_account')} <Link to={`/login/${role}`}>{t('sign_in')}</Link></>}>
    <nav className="role-tabs" aria-label="Choose account type">{(['veteran', 'recruiter', 'consultant'] as const).map((item) => <Link key={item} aria-current={role === item ? 'page' : undefined} className={role === item ? 'is-active' : ''} to={item === 'veteran' ? '/register' : `/register/${item}`}>{item === 'consultant' ? 'Consultant' : item === 'recruiter' ? 'Recruiter' : 'Veteran'}</Link>)}</nav>
    <form className="auth-form" onSubmit={submit}>
      <label>{t('call_me')}<input name="display_name" autoComplete="name" maxLength={120} required placeholder={t('your_name')} /></label>
      <label>{t('email')}<input name="email" type="email" autoComplete="email" maxLength={254} required placeholder="you@example.com" /></label>
      <label>{t('mobile')} <span className="optional-label">{t('optional')}</span><input name="phone_number" type="tel" autoComplete="tel" maxLength={20} placeholder="+91 98765 43210" /></label>
      <label>{t('create_password')}<input name="password" type="password" autoComplete="new-password" minLength={10} required placeholder="At least 10 characters" /><span className="field-hint">{t('password_hint')}</span></label>
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="button button-primary auth-submit" disabled={saving}>{saving ? t('creating_account') : t('create_my_account')}</button>
      <p className="form-legal">{role === 'veteran' ? t('legal') : 'Your account gives you access to your own workspace. Additional role workflows will be added as they become available.'}</p>
    </form>
  </AuthFrame>
}

export { RegisterPage }
