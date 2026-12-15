import { useEffect, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, Check, ShieldCheck } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { authenticatedApi } from '../auth/AuthProvider'
import { LanguageSwitcher, useLanguage } from '../../i18n/LanguageProvider'

type Profile = {
  service_branch: string; service_role: string; career_interest: string
  responsibility_notes: string; supervises_people: boolean | null; team_size: number | null
  equipment_used: string; maintains_records: boolean; logistics_experience: boolean
  trains_personnel: boolean; technical_maintenance: boolean; communication_systems: boolean
  self_described_skills: string; education_level: string; education_details: string
  military_training: string; certifications: string
}

const empty: Profile = {
  service_branch: '', service_role: '', career_interest: '', responsibility_notes: '',
  supervises_people: null, team_size: null, equipment_used: '', maintains_records: false,
  logistics_experience: false, trains_personnel: false, technical_maintenance: false,
  communication_systems: false, self_described_skills: '', education_level: '',
  education_details: '', military_training: '', certifications: '',
}
const steps = ['responsibilities', 'equipment_experience', 'skills_education', 'review']
const checks: Array<[keyof Profile, string]> = [
  ['maintains_records', 'maintained_records'], ['logistics_experience', 'logistics'],
  ['trains_personnel', 'trained'], ['technical_maintenance', 'technical'],
  ['communication_systems', 'communications'],
]
const educationLabels: Record<string, string> = {
  below_tenth: 'below_10th', tenth: 'tenth', twelfth: 'twelfth', diploma: 'diploma', iti: 'iti',
  graduation: 'graduation', postgraduate: 'postgraduate', military: 'military_education', other: 'other',
}

function ProfileBuilderPage() {
  const { t } = useLanguage()
  const navigate = useNavigate()
  const [profile, setProfile] = useState<Profile>(empty)
  const [step, setStep] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadFailed, setLoadFailed] = useState(false)
  const [retry, setRetry] = useState(0)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    setLoading(true)
    setLoadFailed(false)
    authenticatedApi<{ data: { profile: Profile } }>('/v1/veteran/profile/')
      .then((result) => setProfile({ ...empty, ...result.data.profile }))
      .catch((requestError: Error) => { setError(requestError.message); setLoadFailed(true) })
      .finally(() => setLoading(false))
  }, [retry])

  function update<K extends keyof Profile>(key: K, value: Profile[K]) {
    setProfile((current) => ({ ...current, [key]: value }))
  }

  async function save() {
    setSaving(true); setError('')
    try {
      const result = await authenticatedApi<{ data: { profile: Profile } }>('/v1/veteran/profile/', {
        method: 'PATCH', body: JSON.stringify(profile),
      })
      setProfile({ ...empty, ...result.data.profile })
      return true
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('could_not_save'))
      return false
    } finally { setSaving(false) }
  }

  async function next(event: FormEvent) {
    event.preventDefault()
    if (await save()) setStep((current) => Math.min(3, current + 1))
  }

  async function confirm() {
    setSaving(true); setError('')
    try {
      await authenticatedApi('/v1/veteran/profile/confirm/', { method: 'POST', body: JSON.stringify({ confirmed: true }) })
      navigate('/dashboard')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('could_not_confirm'))
    } finally { setSaving(false) }
  }

  if (loading) return <main className="route-loading" aria-live="polite">{t('checking_profile')}</main>
  if (loadFailed) return <main className="route-loading" role="alert"><p>{error}</p><button className="button button-primary" onClick={() => { setError(''); setRetry((count) => count + 1) }}>{t('retry')}</button></main>
  const text = (key: keyof Profile, label: string, placeholder: string) => <label>{t(label)}<textarea rows={3} value={String(profile[key] ?? '')} placeholder={t(placeholder)} onChange={(event) => update(key, event.target.value as never)} /></label>
  const canConfirm = Boolean(profile.service_branch && profile.career_interest && (profile.service_role || profile.responsibility_notes))
  const intro = [
    'describe_work', 'equipment_desc', 'skills_desc', 'review_desc',
  ][step]

  return <main className="onboarding-page">
    <header className="auth-header"><Link className="brand" to="/account"><span className="brand-mark">S</span><span className="brand-name">sainik<span>setu</span></span></Link><div className="auth-header-actions"><LanguageSwitcher /><Link className="save-later" to="/account"><ArrowLeft size={14} /> {t('save_later')}</Link></div></header>
    <section className="onboarding-card builder-card">
      <div className="auth-kicker"><ShieldCheck size={15} /> {t('experience_words')}</div>
      <div className="progress-heading"><div><span>{t('step_of_four', { step: step + 1 })}</span><strong>{t('complete', { percent: (step + 1) * 25 })}</strong></div><div className="progress-track"><span style={{ width: `${(step + 1) * 25}%` }} /></div></div>
      <div className="step-indicator">{steps.map((_, index) => <span className={index === step ? 'step-active' : ''} key={index}>{index + 1}</span>)}</div>
      <div className="onboarding-copy"><h1>{t(steps[step])}</h1><p>{t(intro)}</p></div>
      {error && <p className="form-error" role="alert">{error}</p>}
      {step < 3 ? <form className="auth-form onboarding-form" onSubmit={next}>
        {step === 0 && <>
          {text('responsibility_notes', 'main_responsibilities', 'typical_task')}
          <label>{t('supervise')}<select value={profile.supervises_people === null ? '' : String(profile.supervises_people)} onChange={(event) => update('supervises_people', event.target.value === '' ? null : event.target.value === 'true')}><option value="">{t('select_one')}</option><option value="true">{t('yes')}</option><option value="false">{t('no')}</option></select></label>
          {profile.supervises_people && <label>{t('team_size')}<input type="number" min="1" max="32767" value={profile.team_size ?? ''} onChange={(event) => update('team_size', event.target.value ? Number(event.target.value) : null)} /></label>}
        </>}
        {step === 1 && <>
          {text('equipment_used', 'equipment_used', 'equipment_placeholder')}
          <div className="builder-checks">{checks.map(([key, label]) => <label key={key}><input type="checkbox" checked={Boolean(profile[key])} onChange={(event) => update(key, event.target.checked as never)} />{t(label)}</label>)}</div>
        </>}
        {step === 2 && <>
          <label>{t('education_level')}<select value={profile.education_level} onChange={(event) => update('education_level', event.target.value)}><option value="">{t('select_if_wish')}</option>{[['below_tenth', 'below_10th'], ['tenth', 'tenth'], ['twelfth', 'twelfth'], ['diploma', 'diploma'], ['iti', 'iti'], ['graduation', 'graduation'], ['postgraduate', 'postgraduate'], ['military', 'military_education'], ['other', 'other']].map(([value, label]) => <option value={value} key={value}>{t(label)}</option>)}</select></label>
          {text('education_details', 'education_details', 'education_placeholder')}{text('military_training', 'military_training', 'training_placeholder')}{text('certifications', 'certifications', 'certifications_placeholder')}{text('self_described_skills', 'skills_highlight', 'skills_placeholder')}
        </>}
        <div className="onboarding-actions">{step > 0 && <button type="button" className="button button-secondary" onClick={() => setStep((current) => current - 1)}>{t('back')}</button>}<button className="button button-primary" disabled={saving}>{saving ? t('saving') : t('save_continue')} <ArrowRight size={15} /></button></div>
      </form> : <>
        <div className="resume-note"><strong>{profile.service_role || t('your_experience')}{profile.service_branch ? ` · ${t(profile.service_branch === 'other' ? 'another_service' : profile.service_branch)}` : ''}</strong><span>{profile.responsibility_notes || t('no_responsibilities')}</span>{profile.equipment_used && <span><b>{t('equipment')}:</b> {profile.equipment_used}</span>}{profile.self_described_skills && <span><b>{t('skills')}:</b> {profile.self_described_skills}</span>}{profile.education_level && <span><b>{t('education')}:</b> {t(educationLabels[profile.education_level] ?? profile.education_level)}</span>}</div>
        <p className="onboarding-privacy">{t('summary_note')}</p>
        {!canConfirm && <div className="resume-note"><strong>{t('add_details')}</strong><span>{t('confirm_needs')}</span><Link className="resume-inline-link" to="/onboarding">{t('complete_basic')} <ArrowRight size={13} /></Link></div>}
        <div className="onboarding-actions"><button className="button button-secondary" onClick={() => setStep(2)}>{t('edit')}</button>{canConfirm ? <button className="button button-primary" disabled={saving} onClick={confirm}>{saving ? t('saving') : t('confirm_profile')} <Check size={15} /></button> : <Link className="button button-primary" to="/onboarding">{t('complete_basic_short')} <ArrowRight size={15} /></Link>}</div>
      </>}
    </section>
  </main>
}

export { ProfileBuilderPage }
