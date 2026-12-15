import { useCallback, useEffect, useState } from 'react'
import { ArrowRight, Check, Compass, FileText, LogOut, RefreshCw, ShieldCheck, Sparkles } from 'lucide-react'
import { Link, Navigate } from 'react-router-dom'
import { authenticatedApi, useAuth } from '../auth/AuthProvider'
import { LanguageSwitcher, useLanguage } from '../../i18n/LanguageProvider'
import { CareerWorkspace } from '../career/CareerWorkspace'
import './dashboard.css'

type Profile = {
  service_branch: string; service_role: string; career_interest: string
  completion_percent: number; profile_completed: boolean; profile_completed_at: string | null
  profile_confirmed: boolean; profile_source: '' | 'builder' | 'resume'; source_resume: string | null
}
type Resume = { id: string; original_filename: string; parse_status: 'extracted' | 'needs_ocr' }
type SkillEvidence = { source: string; text: string }
type ExtractedSkill = { name: string; category: string; evidence: SkillEvidence[] }
type ExtractionResult = {
  engine: string; profile_source: 'builder' | 'resume'; skills: ExtractedSkill[]
  transferable_skills: string[]; domain_knowledge: string[]
  experience: { roles: string[]; years_of_service: number | null; responsibilities: string[]; team_size: number | null; summary: string }
  education: string[]; certifications: string[]; military_training: string[]; achievements: string[]
  career_interest: string; keywords: string[]; review_note: string
}
type Extraction = { status: 'profile_required' | 'not_started' | 'stale' | 'completed'; result: ExtractionResult | null; engine_version?: string; completed_at: string | null }
const laterStages = [
  'stage_learning', 'stage_consultation',
  'stage_training', 'stage_assessment', 'stage_readiness', 'stage_resume', 'stage_interview',
  'stage_jobs', 'stage_application', 'stage_recruiter', 'stage_candidate_matching', 'stage_comparison',
  'stage_shortlist', 'stage_admin', 'stage_verification', 'stage_moderation', 'stage_analytics',
  'stage_outcome', 'stage_feedback', 'stage_ai_feedback', 'stage_growth',
]

function DashboardPage() {
  const { user, signOut } = useAuth()
  const { t } = useLanguage()
  const [profile, setProfile] = useState<Profile | null>(null)
  const [resumes, setResumes] = useState<Resume[]>([])
  const [extraction, setExtraction] = useState<Extraction | null>(null)
  const [extracting, setExtracting] = useState(false)
  const [extractionError, setExtractionError] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const [view, setView] = useState<'overview' | 'skills' | 'career'>('overview')

  const load = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const [profileResult, resumeResult, extractionResult] = await Promise.all([
        authenticatedApi<{ data: { profile: Profile } }>('/v1/veteran/profile/'),
        authenticatedApi<{ data: { resumes: Resume[] } }>('/v1/veteran/resumes/'),
        authenticatedApi<{ data: Extraction }>('/v1/veteran/profile/skill-extraction/'),
      ])
      setProfile(profileResult.data.profile)
      setResumes(resumeResult.data.resumes)
      setExtraction(extractionResult.data)
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('dashboard_load_error'))
    } finally { setLoading(false) }
  }, [])

  useEffect(() => { void load() }, [load, reload])

  async function runExtraction() {
    setExtracting(true)
    setExtractionError('')
    try {
      const result = await authenticatedApi<{ data: Extraction }>('/v1/veteran/profile/skill-extraction/', { method: 'POST' })
      setExtraction(result.data)
    } catch (requestError) {
      setExtractionError(requestError instanceof Error ? requestError.message : t('dashboard_load_error'))
    } finally {
      setExtracting(false)
    }
  }

  if (loading) return <main className="route-loading" aria-live="polite">{t('career_progress')}…</main>
  if (error) return <main className="route-loading dashboard-load-error"><p role="alert">{error}</p><button className="button button-primary" onClick={() => setReload((count) => count + 1)}>{t('retry')}</button></main>
  if (!profile?.profile_completed) return <Navigate to="/onboarding" replace />

  const selectedResume = resumes.find((resume) => resume.id === profile.source_resume)
  const careerDataComplete = profile.profile_confirmed
  const nextStepLabel = careerDataComplete
    ? profile.profile_source === 'resume' ? t('resume_linked_desc') : t('smart_builder')
    : resumes.length ? t('review_extracted') : t('resume_or_builder')

  return <main className="dashboard-page">
    <header className="auth-header dashboard-header"><Link className="brand" to="/" aria-label="SainikSetu home"><span className="brand-mark">S</span><span className="brand-name">sainik<span>setu</span></span></Link><div className="auth-header-actions"><LanguageSwitcher /><button className="back-link signout-button" onClick={signOut}><LogOut size={15}/> {t('sign_out')}</button></div></header>
    <section className="dashboard-main">
      <div className="dashboard-welcome"><div><div className="auth-kicker"><Compass size={15}/> {t('veteran_hub').toUpperCase()}</div><h1>{t('welcome', { name: user?.display_name.split(' ')[0] ?? '' })}</h1><p>{t('profile_saved')}</p></div><div className="dashboard-profile-status"><ShieldCheck size={18}/><span><strong>{t('profile_completed')}</strong><small>{t('account_confirmed')}</small></span></div></div>

      <nav className="dashboard-nav" aria-label={t('dashboard_navigation')}>
        {(['overview', 'skills', 'career'] as const).map((item) => <button key={item} type="button" className={view === item ? 'is-active' : ''} aria-pressed={view === item} onClick={() => setView(item)}>{t(`dashboard_view_${item}`)}</button>)}
      </nav>

      <div hidden={view !== 'overview'}>
      <section className="dashboard-section" aria-labelledby="next-step-title"><div className="dashboard-section-heading"><div><span className="dashboard-overline">{t('next_step').toUpperCase()}</span><h2 id="next-step-title">{t('resume_or_builder')}</h2></div><span className="dashboard-current-stage">{nextStepLabel}</span></div>
        {selectedResume && <div className="resume-note dashboard-resume-status"><strong>{t('saved_resume', { name: selectedResume.original_filename })}</strong><span>{t('resume_linked_desc')}</span></div>}
        {resumes.filter((resume) => resume.id !== profile.source_resume).map((resume) => <div className="dashboard-resume-status resume-note" key={resume.id}><strong>{t('saved_resume', { name: resume.original_filename })}</strong><span>{resume.parse_status === 'extracted' ? t('review_extracted') : t('scanned_resume')}</span></div>)}
        {!careerDataComplete && <div className="dashboard-choice-grid">
          <article className="dashboard-choice"><div className="dashboard-choice-icon"><FileText size={19}/></div><div><span className="dashboard-overline">{t('existing_resume').toUpperCase()}</span><h3>{t('upload_resume')}</h3><p>{t('save_resume_privately')}</p></div><Link className="button button-primary" to="/resume-upload">{resumes.length ? t('review_manage_resume') : t('upload_resume_action')} <ArrowRight size={15}/></Link></article>
          <article className="dashboard-choice"><div className="dashboard-choice-icon"><Compass size={19}/></div><div><span className="dashboard-overline">{t('no_resume').toUpperCase()}</span><h3>{t('guided_questions')}</h3><p>{t('guided_desc')}</p></div><Link className="button button-secondary" to="/profile-builder">{t('build_profile')} <ArrowRight size={15}/></Link></article>
        </div>}
        {careerDataComplete && <div className="dashboard-complete"><Check size={17}/><span><strong>{t('unified_ready')}</strong><small>{profile.profile_source === 'resume' ? t('based_resume') : t('built_from_experience')}</small></span><Link className="back-link" to={profile.profile_source === 'resume' ? '/resume-upload' : '/profile-builder'}>{t('review_source')} <ArrowRight size={14}/></Link></div>}
      </section>

      <section className="dashboard-section dashboard-overview-progress" aria-labelledby="overview-progress-title">
        <div className="dashboard-section-heading"><div><span className="dashboard-overline">{t('career_progress').toUpperCase()}</span><h2 id="overview-progress-title">{t('path_forward')}</h2></div></div>
        <ol className="dashboard-stage-list"><li className="dashboard-stage is-complete"><span className="dashboard-stage-marker"><Check size={13}/></span><span><strong>{t('onboarding_profile')}</strong><small>{t('completed_coverage', { percent: profile.completion_percent })}</small></span></li><li className={`dashboard-stage ${extraction?.status === 'completed' ? 'is-complete' : careerDataComplete ? 'is-current' : 'is-pending'}`}><span className="dashboard-stage-marker">{extraction?.status === 'completed' ? <Check size={13}/> : <Sparkles size={12}/>}</span><span><strong>{t('stage_extraction_title')}</strong><small>{extraction?.status === 'completed' ? t('completed') : careerDataComplete ? extraction?.status === 'stale' ? t('extraction_stale') : t('ready_start') : t('extraction_profile_required')}</small></span></li></ol>
        <div className="dashboard-overview-actions"><button className="button button-secondary" type="button" onClick={() => setView('skills')}>{t('dashboard_view_skills')} <ArrowRight size={14}/></button><button className="button button-secondary" type="button" onClick={() => setView('career')}>{t('dashboard_view_career')} <ArrowRight size={14}/></button></div>
        <details className="dashboard-future"><summary>{t('dashboard_coming_later')} <span>{laterStages.length}</span></summary><p>{t('future_unlock')}</p><ul>{laterStages.map((stage) => <li key={stage}>{t(stage)}</li>)}</ul></details>
      </section>
      </div>

      <div hidden={view !== 'skills'}>
      <section className="dashboard-section dashboard-progress" aria-labelledby="progress-title"><div className="dashboard-section-heading"><div><span className="dashboard-overline">{t('career_progress').toUpperCase()}</span><h2 id="progress-title">{t('stage_extraction_title')}</h2></div></div>
        <div className="dashboard-extraction">
          <div className="dashboard-extraction-heading"><span className="dashboard-choice-icon"><Sparkles size={18}/></span><div><strong>{t('extraction_help')}</strong><p>{t('extraction_method')}</p></div></div>
          {!careerDataComplete && <p className="extraction-inline-note">{t('extraction_profile_required')}</p>}
          {careerDataComplete && <button className="button button-primary extraction-action" onClick={() => void runExtraction()} disabled={extracting}>{extracting ? <><RefreshCw size={15} className="spin"/> {t('extraction_running')}</> : extraction?.status === 'completed' ? <><RefreshCw size={15}/> {t('extraction_rerun')}</> : <><Sparkles size={15}/> {t('extraction_run')}</>}</button>}
          {extractionError && <p className="form-error" role="alert">{extractionError}</p>}
          {extraction?.status === 'stale' && <p className="extraction-inline-note">{t('extraction_stale')}</p>}
          {extraction?.result && extraction.status !== 'profile_required' && <details className="extraction-results">
            <summary className="extraction-result-title"><strong>{t('extraction_done')} · {extraction.result.skills.length} {t('dashboard_skills_found')}</strong><span>{t('dashboard_view_results')}</span></summary>
            <p className="extraction-review-note">{t('extraction_review')}</p>
            <div className="extraction-result-section"><h4>{t('extraction_skills')} ({extraction.result.skills.length})</h4>{extraction.result.skills.length ? <div className="extracted-skills">{extraction.result.skills.map((skill) => <details className="extracted-skill" key={`${skill.category}-${skill.name}`}><summary><span>{skill.name}</span><small>{t(`category_${skill.category}`)}</small></summary><ul>{skill.evidence.map((item, index) => <li key={`${item.source}-${index}`}>{item.text}</li>)}</ul></details>)}</div> : <p>{t('extraction_empty')}</p>}</div>
            {extraction.result.transferable_skills.length > 0 && <div className="extraction-result-section"><h4>{t('extraction_transferable')}</h4><p>{extraction.result.transferable_skills.join(' · ')}</p></div>}
            {extraction.result.domain_knowledge.length > 0 && <div className="extraction-result-section"><h4>{t('extraction_domain')}</h4><p>{extraction.result.domain_knowledge.join(' · ')}</p></div>}
            <div className="extraction-result-section"><h4>{t('extraction_experience')}</h4>{extraction.result.experience.years_of_service !== null && <p><strong>{t('extraction_years')}:</strong> {extraction.result.experience.years_of_service}</p>}{extraction.result.experience.roles.length > 0 && <p><strong>{t('extraction_roles')}:</strong> {extraction.result.experience.roles.join(', ')}</p>}{extraction.result.experience.summary && <p>{extraction.result.experience.summary}</p>}{extraction.result.experience.responsibilities.length > 0 && <ul>{extraction.result.experience.responsibilities.map((item, index) => <li key={index}>{item}</li>)}</ul>}</div>
            {extraction.result.education.length > 0 && <div className="extraction-result-section"><h4>{t('extraction_education')}</h4><p>{extraction.result.education.join(' · ')}</p></div>}
            {extraction.result.certifications.length > 0 && <div className="extraction-result-section"><h4>{t('extraction_certifications')}</h4><p>{extraction.result.certifications.join(' · ')}</p></div>}
            {extraction.result.military_training.length > 0 && <div className="extraction-result-section"><h4>{t('extraction_training')}</h4><p>{extraction.result.military_training.join(' · ')}</p></div>}
            {extraction.result.achievements.length > 0 && <div className="extraction-result-section"><h4>{t('extraction_achievements')}</h4><ul>{extraction.result.achievements.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}
          </details>}
        </div>
      </section>
      </div>
      <div hidden={view !== 'career'}>
      <CareerWorkspace revision={`${extraction?.status ?? ''}-${extraction?.completed_at ?? ''}`} />
      </div>
      <p className="dashboard-privacy">{t('dashboard_privacy')}</p>
    </section>
  </main>
}

export { DashboardPage }
