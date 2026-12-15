import { ArrowDown, ArrowRight, ArrowUpRight, Compass, ShieldCheck, Sparkles } from 'lucide-react'
import { Link, Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from '../features/auth/AuthProvider'
import { LoginPage } from '../features/auth/LoginPage'
import { RegisterPage } from '../features/auth/RegisterPage'
import { AccountPage } from '../features/auth/AccountPage'
import { CompletedProfileRoute, ProtectedRoute } from '../features/auth/ProtectedRoute'
import { OnboardingPage } from '../features/onboarding/OnboardingPage'
import { ProfileBuilderPage } from '../features/onboarding/ProfileBuilderPage'
import { ResumeUploadPage } from '../features/onboarding/ResumeUploadPage'
import { DashboardPage } from '../features/dashboard/DashboardPage'
import { AdminWorkspace, ProfessionalWorkspace } from '../features/workspaces/WorkspacePages'
import { LanguageSwitcher, useLanguage } from '../i18n/LanguageProvider'

const steps = [
  { number: '01', icon: Compass, title: 'step1_title', description: 'step1_desc' },
  { number: '02', icon: Sparkles, title: 'step2_title', description: 'step2_desc' },
  { number: '03', icon: ShieldCheck, title: 'step3_title', description: 'step3_desc' },
]

function LandingPage() {
  const { user, signOut } = useAuth()
  const { t } = useLanguage()
  return (
    <main>
      <header className="site-header">
        <a className="brand" href="#home" aria-label="SainikSetu home"><span className="brand-mark" aria-hidden="true">S</span><span className="brand-name">sainik<span>setu</span></span></a>
        <nav className="header-nav" aria-label="Main navigation"><a href="#how-it-works">{t('how_it_works')}</a><a href="#built-for-you">{t('built_for_you')}</a></nav>
        <div className="header-actions">
          <LanguageSwitcher />{user ? <><Link className="header-link" to={user.role === 'veteran' ? '/dashboard' : '/account'}>{t('my_account')}</Link><button className="text-button" onClick={signOut}>{t('sign_out')}</button></> : <><Link className="header-link" to="/login">{t('sign_in')}</Link><Link className="header-cta" to="/register">{t('get_started')} <ArrowUpRight size={16} aria-hidden="true" /></Link></>}
        </div>
      </header>

      <section className="hero" id="home">
        <div className="hero-copy">
          <div className="eyebrow"><span className="eyebrow-dot" /> {t('landing_eyebrow')}</div>
          <h1>{t('landing_title')}</h1>
          <p className="hero-description">{t('landing_description')}</p>
          <div className="hero-actions"><Link className="button button-primary" to="/register">{t('build_profile')} <ArrowRight size={17} aria-hidden="true" /></Link><a className="button button-secondary" href="#how-it-works">{t('see_how')}</a></div>
          <p className="reassurance"><ShieldCheck size={16} aria-hidden="true" /> {t('no_resume_needed')}</p>
        </div>
        <div className="hero-art" role="img" aria-label="Illustration of a path forward from service experience">
          <div className="art-orbit orbit-one" /><div className="art-orbit orbit-two" /><div className="art-sun" /><div className="art-path" /><div className="art-hill hill-back" /><div className="art-hill hill-front" />
          <div className="art-label label-service"><span className="label-dot dot-dark" /> {t('service_label')}</div><div className="art-label label-future"><span className="label-dot dot-gold" /> {t('future_label')} <ArrowUpRight size={14} aria-hidden="true" /></div>
          <div className="art-caption">{t('art_caption')}</div><span className="art-star star-one" aria-hidden="true">✳</span><span className="art-star star-two" aria-hidden="true">✳</span>
        </div>
        <a className="scroll-cue" href="#how-it-works"><span>{t('discover_next')}</span><ArrowDown size={15} aria-hidden="true" /></a>
      </section>

      <section className="intro-band" id="built-for-you">
        <div className="intro-kicker">{t('hub_made')}</div>
        <p>{t('intro_text')}</p>
      </section>

      <section className="journey-section" id="how-it-works">
        <div className="section-heading"><div><div className="eyebrow eyebrow-light">{t('chapter_step')}</div><h2>{t('bridge_title')}</h2></div><p>{t('guidance')}</p></div>
        <div className="step-grid">{steps.map(({ number, icon: Icon, title, description }) => <article className="step-card" key={number}><div className="step-top"><span>{number}</span><Icon size={20} strokeWidth={1.6} aria-hidden="true" /></div><h3>{t(title)}</h3><p>{t(description)}</p></article>)}</div>
      </section>

      <section className="start-section" id="start"><div className="start-icon"><Sparkles size={22} aria-hidden="true" /></div><div><div className="eyebrow">{t('built_next')}</div><h2>{t('story_start')}</h2><p>{t('account_create_intro')}</p></div><Link className="button button-primary" to="/register">{t('create_account')} <ArrowRight size={16} aria-hidden="true" /></Link></section>
      <footer className="site-footer"><a className="brand brand-footer" href="#home"><span className="brand-mark" aria-hidden="true">S</span><span className="brand-name">sainik<span>setu</span></span></a><p>{t('footer_line')}</p><span className="footer-country">{t('made_for')} <span aria-hidden="true">✳</span></span></footer>
    </main>
  )
}

function App() {
  return <Routes>
    <Route path="/" element={<LandingPage />} />
    <Route path="/register" element={<RegisterPage />} />
    <Route path="/register/:role" element={<RegisterPage />} />
    <Route path="/login" element={<LoginPage />} />
    <Route path="/login/:role" element={<LoginPage />} />
    <Route path="/dashboard" element={<ProtectedRoute roles={['veteran']}><DashboardPage /></ProtectedRoute>} />
    <Route path="/onboarding" element={<ProtectedRoute roles={['veteran']}><OnboardingPage /></ProtectedRoute>} />
    <Route path="/profile-builder" element={<ProtectedRoute roles={['veteran']}><CompletedProfileRoute><ProfileBuilderPage /></CompletedProfileRoute></ProtectedRoute>} />
    <Route path="/resume-upload" element={<ProtectedRoute roles={['veteran']}><CompletedProfileRoute><ResumeUploadPage /></CompletedProfileRoute></ProtectedRoute>} />
    <Route path="/account" element={<ProtectedRoute><AccountPage /></ProtectedRoute>} />
    <Route path="/recruiter/dashboard" element={<ProtectedRoute roles={['recruiter']}><ProfessionalWorkspace role="recruiter" /></ProtectedRoute>} />
    <Route path="/consultant/dashboard" element={<ProtectedRoute roles={['consultant']}><ProfessionalWorkspace role="consultant" /></ProtectedRoute>} />
    <Route path="/admin/dashboard" element={<ProtectedRoute roles={['admin']}><AdminWorkspace /></ProtectedRoute>} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
}

export default App
