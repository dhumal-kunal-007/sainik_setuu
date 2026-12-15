import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { LogOut, ShieldCheck } from 'lucide-react'
import { authenticatedApi, useAuth } from '../auth/AuthProvider'
import { LanguageSwitcher, useLanguage } from '../../i18n/LanguageProvider'
import './workspaces.css'

type Profile = { organization: string; designation: string; expertise: string; location: string; bio: string }
const emptyProfile: Profile = { organization: '', designation: '', expertise: '', location: '', bio: '' }

function WorkspaceShell({ children, label }: { children: ReactNode; label: string }) {
  const { user, signOut } = useAuth()
  const { t } = useLanguage()
  return <main className="dashboard-page"><header className="auth-header dashboard-header"><Link className="brand" to="/" aria-label="SainikSetu home"><span className="brand-mark">S</span><span className="brand-name">sainik<span>setu</span></span></Link><div className="auth-header-actions"><LanguageSwitcher /><button className="back-link signout-button" onClick={signOut}><LogOut size={15} /> {t('sign_out')}</button></div></header>
    <section className="dashboard-main"><div className="dashboard-welcome"><div><div className="auth-kicker"><ShieldCheck size={15} /> {label.toUpperCase()}</div><h1>Welcome, {user?.display_name || 'there'}.</h1><p>{user?.email}</p></div></div>{children}</section>
  </main>
}

function ProfessionalWorkspace({ role }: { role: 'recruiter' | 'consultant' }) {
  const [profile, setProfile] = useState<Profile>(emptyProfile)
  const [loading, setLoading] = useState(true)
  const [loadFailed, setLoadFailed] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const load = useCallback(async () => {
    setLoading(true); setLoadFailed(false); setError('')
    try {
      const response = await authenticatedApi<{ data: { profile: Profile } }>('/v1/auth/workspace/')
      setProfile({ ...emptyProfile, ...response.data.profile })
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Unable to load your workspace.')
      setLoadFailed(true)
    } finally { setLoading(false) }
  }, [])
  useEffect(() => { void load() }, [load])

  function update(field: keyof Profile, value: string) { setProfile((current) => ({ ...current, [field]: value })) }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSaving(true); setError(''); setNotice('')
    try {
      const response = await authenticatedApi<{ data: { profile: Profile } }>('/v1/auth/workspace/', { method: 'PATCH', body: JSON.stringify(profile) })
      setProfile({ ...emptyProfile, ...response.data.profile })
      setNotice('Your workspace profile has been saved.')
    } catch (requestError) { setError(requestError instanceof Error ? requestError.message : 'Unable to save your workspace.') }
    finally { setSaving(false) }
  }

  return <WorkspaceShell label={role === 'recruiter' ? 'Recruiter workspace' : 'Career consultant workspace'}>
    <section className="dashboard-section workspace-intro"><h2>{role === 'recruiter' ? 'Your recruitment profile' : 'Your consulting profile'}</h2><p>Tell us about your professional background. These details are currently visible only in your account and to authorized administrators.</p><p className="workspace-notice">{role === 'recruiter' ? 'Job postings and candidate access are not available yet.' : 'Consultation requests and appointment booking are not available yet.'}</p></section>
    <section className="dashboard-section"><h2>Workspace profile</h2>{loading ? <p aria-live="polite">Loading your profile…</p> : loadFailed ? <div role="alert"><p>{error}</p><button className="button button-secondary" onClick={() => void load()}>Try again</button></div> : <form className="auth-form workspace-form" onSubmit={save}>
      <label>Organization<input maxLength={160} value={profile.organization} onChange={(event) => update('organization', event.target.value)} placeholder={role === 'recruiter' ? 'Company or organization' : 'Organization or practice'} /></label>
      <label>Job title<input maxLength={160} value={profile.designation} onChange={(event) => update('designation', event.target.value)} placeholder={role === 'recruiter' ? 'Your recruiting role' : 'Your professional title'} /></label>
      <label>{role === 'recruiter' ? 'Hiring areas' : 'Areas of expertise'}<input maxLength={240} value={profile.expertise} onChange={(event) => update('expertise', event.target.value)} placeholder={role === 'recruiter' ? 'For example: operations, logistics' : 'For example: career planning, interviews'} /></label>
      <label>Location<input maxLength={120} value={profile.location} onChange={(event) => update('location', event.target.value)} placeholder="City or region" /></label>
      <label>About<textarea maxLength={3000} rows={4} value={profile.bio} onChange={(event) => update('bio', event.target.value)} placeholder="Describe your experience and interests" /></label>
      {error && <p className="form-error" role="alert">{error}</p>}{notice && <p className="resume-success" role="status">{notice}</p>}
      <button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : 'Save workspace profile'}</button>
    </form>}</section>
  </WorkspaceShell>
}

type Counts = { veteran: number; recruiter: number; consultant: number; admin: number }
function AdminWorkspace() {
  const [counts, setCounts] = useState<Counts | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const load = useCallback(async () => {
    setLoading(true); setError('')
    try { const response = await authenticatedApi<{ data: { counts: Counts } }>('/v1/auth/admin-dashboard/'); setCounts(response.data.counts) }
    catch (requestError) { setError(requestError instanceof Error ? requestError.message : 'Unable to load the administrator dashboard.') }
    finally { setLoading(false) }
  }, [])
  useEffect(() => { void load() }, [load])
  return <WorkspaceShell label="Administrator workspace"><section className="dashboard-section"><h2>Account overview</h2><p className="workspace-intro-text">Account totals by role. Administration access requires an administrator account with staff permission.</p>
    {loading ? <p aria-live="polite">Loading account totals…</p> : error ? <div role="alert"><p>{error}</p><button className="button button-secondary" onClick={() => void load()}>Try again</button></div> : counts && <div className="workspace-stats">{([['Veterans', counts.veteran], ['Recruiters', counts.recruiter], ['Consultants', counts.consultant], ['Administrators', counts.admin]] as const).map(([label, count]) => <article key={label}><span>{label}</span><strong>{count}</strong></article>)}</div>}
    <p className="workspace-notice">User management is available to authorized staff in Django administration at port 8000. Verification and moderation workflows are planned.</p>
  </section></WorkspaceShell>
}

export { AdminWorkspace, ProfessionalWorkspace }
