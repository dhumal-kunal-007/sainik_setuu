import { useEffect, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Check, FileText, Save } from 'lucide-react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { authenticatedApi } from '../auth/AuthProvider'
import { LanguageSwitcher, useLanguage } from '../../i18n/LanguageProvider'

type Profile = {
  service_branch: string
  service_role: string
  service_start_date: string | null
  service_end_date: string | null
  current_location: string
  preferred_location: string
  career_interest: string
  completion_percent: number
  profile_completed: boolean
  profile_completed_at: string | null
}

const initialProfile: Profile = {
  service_branch: '', service_role: '', service_start_date: null, service_end_date: null,
  current_location: '', preferred_location: '', career_interest: '', completion_percent: 0,
  profile_completed: false, profile_completed_at: null,
}

const steps = [
  { title: 'your_service', intro: 'service_intro' },
  { title: 'where_you_are', intro: 'location_intro' },
  { title: 'what_next', intro: 'career_intro' },
]

function OnboardingPage() {
  const { t } = useLanguage()
  const navigate = useNavigate()
  const [profile, setProfile] = useState<Profile>(initialProfile)
  const [step, setStep] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadFailed, setLoadFailed] = useState(false)
  const [retry, setRetry] = useState(0)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [showSuccess, setShowSuccess] = useState(false)

  useEffect(() => {
    if (!showSuccess) return
    const timer = window.setTimeout(() => navigate('/dashboard', { replace: true }), 1200)
    return () => window.clearTimeout(timer)
  }, [navigate, showSuccess])

  useEffect(() => {
    setLoading(true)
    setLoadFailed(false)
    authenticatedApi<{ data: { profile: Profile } }>('/v1/veteran/profile/')
      .then((result) => setProfile({ ...initialProfile, ...result.data.profile }))
      .catch((requestError: Error) => { setError(requestError.message); setLoadFailed(true) })
      .finally(() => setLoading(false))
  }, [retry])

  function update(field: keyof Profile, value: string | null) {
    setProfile((current) => ({ ...current, [field]: value }))
  }

  async function persist(): Promise<Profile | null> {
    setSaving(true)
    setError('')
    try {
      const result = await authenticatedApi<{ data: { profile: Profile } }>('/v1/veteran/profile/', {
        method: 'PATCH', body: JSON.stringify(profile),
      })
      setProfile({ ...initialProfile, ...result.data.profile })
      return result.data.profile
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('saving_progress'))
      return null
    } finally {
      setSaving(false)
    }
  }

  async function next(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const saved = await persist()
    if (saved) {
      if (step < steps.length - 1) setStep(step + 1)
      else if (saved.profile_completed) setShowSuccess(true)
      else setError(t('add_required'))
    }
  }

  async function saveForLater() {
    if (await persist()) navigate('/')
  }

  if (loading) return <main className="route-loading" aria-live="polite">{t('checking_profile')}</main>
  if (loadFailed) return <main className="route-loading" role="alert"><p>{error}</p><button className="button button-primary" onClick={() => { setError(''); setRetry((count) => count + 1) }}>{t('retry')}</button></main>

  if (profile.profile_completed && !showSuccess) return <Navigate to="/dashboard" replace />
  if (showSuccess) return <main className="onboarding-page"><section className="onboarding-card profile-success" role="status"><div className="success-mark"><Check size={24} /></div><h1>{t('profile_completed')}</h1><p>{t('profile_success_desc')}</p><span>{t('opening_dashboard')}</span></section></main>

  const currentStep = steps[step]
  return <main className="onboarding-page">
    <header className="auth-header"><Link className="brand" to="/" aria-label="SainikSetu home"><span className="brand-mark">S</span><span className="brand-name">sainik<span>setu</span></span></Link><div className="auth-header-actions"><LanguageSwitcher /><button className="save-later" onClick={saveForLater}><Save size={15} /> {t('save_later')}</button></div></header>
    <section className="onboarding-card">
      <Link className="back-link" to="/"><ArrowLeft size={15} /> {t('return_home_action')}</Link>
      <div className="progress-heading"><div><span>{t('profile_setup')}</span><strong>{t('complete', { percent: profile.completion_percent })}</strong></div><div className="progress-track" role="progressbar" aria-label={t('profile_setup')} aria-valuemin={0} aria-valuemax={100} aria-valuenow={profile.completion_percent}><span style={{ width: `${profile.completion_percent}%` }} /></div></div>
      <div className="step-indicator" aria-label={t('step', { step: step + 1, total: steps.length })}>{steps.map((item, index) => <span className={index <= step ? 'step-active' : ''} key={item.title}>{index < step ? <Check size={13} /> : `0${index + 1}`}</span>)}</div>
      <div className="onboarding-copy"><div className="eyebrow">{t('questions_step', { step: step + 1, total: steps.length })}</div><h1>{t(currentStep.title)}</h1><p>{t(currentStep.intro)}</p></div>
      <form className="auth-form onboarding-form" onSubmit={next}>
        {step === 0 && <>
          <label>{t('service_question')}<select required value={profile.service_branch} onChange={(event) => update('service_branch', event.target.value)}><option value="">{t('choose_service')}</option><option value="army">{t('army')}</option><option value="navy">{t('navy')}</option><option value="air_force">{t('air_force')}</option><option value="coast_guard">{t('coast_guard')}</option><option value="other">{t('another_service')}</option></select></label>
          <label>{t('work_question')}<textarea value={profile.service_role} maxLength={160} onChange={(event) => update('service_role', event.target.value)} placeholder={t('work_placeholder')} rows={3} /></label>
          <p className="field-hint">{t('own_words_hint')}</p>
        </>}
        {step === 1 && <>
          <div className="form-row"><label>{t('service_start')} <span className="optional-label">{t('optional')}</span><input type="date" value={profile.service_start_date || ''} onChange={(event) => update('service_start_date', event.target.value || null)} /></label><label>{t('service_end')} <span className="optional-label">{t('optional')}</span><input type="date" value={profile.service_end_date || ''} onChange={(event) => update('service_end_date', event.target.value || null)} /></label></div>
          <label>{t('based_now')}<input value={profile.current_location} maxLength={120} onChange={(event) => update('current_location', event.target.value)} placeholder={t('city_district')} /></label>
          <label>{t('preferred_work')} <span className="optional-label">{t('optional')}</span><input value={profile.preferred_location} maxLength={120} onChange={(event) => update('preferred_location', event.target.value)} placeholder={t('anywhere_india')} /></label>
        </>}
        {step === 2 && <>
          <label>{t('interest_question')}<input required value={profile.career_interest} maxLength={160} onChange={(event) => update('career_interest', event.target.value)} placeholder={t('interest_placeholder')} /></label>
          <div className="resume-note"><strong>{t('no_resume_problem')}</strong><span>{t('no_resume_desc')} <Link className="resume-inline-link" to="/resume-upload"><FileText size={13}/> {t('upload_here')}</Link></span></div>
        </>}
        {error && <p className="form-error" role="alert">{error}</p>}
        <div className="onboarding-actions">{step > 0 && <button className="button button-secondary" type="button" onClick={() => setStep(step - 1)}><ArrowLeft size={15} /> {t('back')}</button>}<button className="button button-primary" disabled={saving}>{saving ? t('saving') : step === steps.length - 1 ? t('save_profile') : t('save_continue')} <ArrowRight size={15} /></button></div>
      </form>
      <p className="onboarding-privacy">{t('profile_privacy')}</p>
    </section>
  </main>
}

export { OnboardingPage }
