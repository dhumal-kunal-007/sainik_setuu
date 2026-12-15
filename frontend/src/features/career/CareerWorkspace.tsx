import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { authenticatedApi } from '../auth/AuthProvider'
import './career.css'

type Evidence = { source: string; text: string }
type Translation = { skill: string; civilian_description: string; evidence: Evidence[] }
type Path = { id: string; title: string; description: string; required_skills: string[]; matching_skills: string[] }
type Target = { title: string; description: string; required_skills: string[] }
type Match = { score: number | null; matched: { requirement: string; evidence: Evidence[] }[]; gaps: string[]; required_count: number }
type Workspace = { extraction_status: 'profile_required' | 'not_started' | 'stale' | 'completed'; translations: Translation[]; suggestions: Path[]; target: Target | null; match: Match | null }

function CareerWorkspace({ revision }: { revision: string }) {
  const [workspace, setWorkspace] = useState<Workspace | null>(null)
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [skills, setSkills] = useState('')
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [view, setView] = useState<'translation' | 'paths' | 'target'>('translation')
  const [showAllSkills, setShowAllSkills] = useState(false)

  const load = useCallback(async () => {
    setLoading(true); setError('')
    try {
      const response = await authenticatedApi<{ data: Workspace }>('/v1/career/workspace/')
      setWorkspace(response.data)
      setTitle(response.data.target?.title ?? '')
      setDescription(response.data.target?.description ?? '')
      setSkills(response.data.target?.required_skills.join('\n') ?? '')
      return true
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Could not load your career workspace.')
      return false
    } finally { setLoading(false) }
  }, [])

  useEffect(() => { void load() }, [load, revision])

  function choose(path: Path) {
    setTitle(path.title); setDescription(path.description); setSkills(path.required_skills.join('\n')); setNotice('')
    setError(''); setView('target')
  }

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const required = skills.split(/[\n,]+/).map((item) => item.trim()).filter(Boolean)
    if (!required.length) { setError('Add at least one skill requirement.'); return }
    setSaving(true); setError(''); setNotice('')
    try {
      await authenticatedApi('/v1/career/target/', { method: 'PUT', body: JSON.stringify({ title, description, required_skills: required }) })
      if (await load()) setNotice('Career target saved. Your match has been updated.')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Could not save your career target.')
    } finally { setSaving(false) }
  }

  return <section className="dashboard-section career-workspace" aria-labelledby="career-workspace-title">
    <div className="dashboard-section-heading"><div><span className="dashboard-overline">YOUR NEXT STEP</span><h2 id="career-workspace-title">Explore your career options</h2></div></div>
    <p>Translate your experience, explore example roles, and compare your skills with a role you choose.</p>
    {loading ? <p aria-live="polite">Loading your career workspace…</p> : !workspace ? <div role="alert"><p>{error}</p><button className="button button-secondary" onClick={() => void load()}>Try again</button></div> : <>
      {workspace.extraction_status !== 'completed' && <p className="career-message">{workspace.extraction_status === 'profile_required' ? 'Confirm your career profile, then run skill extraction in My skills to unlock your personalized results.' : workspace.extraction_status === 'stale' ? 'Your profile has changed. Run skill extraction again in My skills to update your results.' : 'Run skill extraction in My skills to unlock your personalized results.'}</p>}
      <nav className="career-nav" aria-label="Career options sections">{([['translation', 'Translated skills'], ['paths', 'Career paths'], ['target', 'Target & match']] as const).map(([key, label]) => <button key={key} type="button" className={view === key ? 'is-active' : ''} aria-pressed={view === key} onClick={() => setView(key)}>{label}</button>)}</nav>
      <div className="career-block" hidden={view !== 'translation'}><h3>Military-to-civilian translation</h3><p>These suggestions are based on your extracted experience. Review the evidence and adjust the wording for your own use.</p>
        {workspace.translations.length ? <><div className="career-grid">{(showAllSkills ? workspace.translations : workspace.translations.slice(0, 6)).map((item) => <article className="career-card" key={item.skill}><h4>{item.skill}</h4><p>{item.civilian_description}</p>{item.evidence.length > 0 && <details><summary>View profile evidence</summary><ul>{item.evidence.map((evidence, index) => <li key={index}>{evidence.text}</li>)}</ul></details>}</article>)}</div>{workspace.translations.length > 6 && <button className="career-show-more" type="button" onClick={() => setShowAllSkills((current) => !current)}>{showAllSkills ? 'Show fewer skills' : `Show all ${workspace.translations.length} skills`}</button>}</> : <p className="field-hint">No extracted skills to translate yet.</p>}
      </div>
      <div className="career-block" hidden={view !== 'paths'}><h3>Career path suggestions</h3><p>Explore example career directions. These are not live vacancies or guarantees of suitability.</p><div className="career-grid">{workspace.suggestions.map((path) => <article className="career-card" key={path.id}><h4>{path.title}</h4><p>{path.description}</p>{workspace.extraction_status === 'completed' && <p className="field-hint">{path.matching_skills.length ? `Related skills: ${path.matching_skills.join(', ')}` : 'No related skills found in your current extraction.'}</p>}<button className="button button-secondary" type="button" onClick={() => choose(path)}>Use as target</button></article>)}</div></div>
      <div className="career-target-layout" hidden={view !== 'target'}>
      <form className="career-block auth-form" id="career-target" onSubmit={save}><h3>Target career or job</h3><p>Choose an example in Career paths or enter a role and its requirements yourself. Add one skill per line.</p>
        <label>Role title<input required maxLength={160} value={title} onChange={(event) => setTitle(event.target.value)} placeholder="For example, operations coordinator" /></label>
        <label>Role notes <span className="optional-label">Optional</span><textarea maxLength={5000} rows={3} value={description} onChange={(event) => setDescription(event.target.value)} /></label>
        <label>Required skills<textarea required rows={5} value={skills} onChange={(event) => setSkills(event.target.value)} placeholder={'Logistics coordination\nInventory management'} /></label>
        <p className="field-hint">Use the same skill names shown in your extracted skills for exact matching. Up to 30 skills, 100 characters each.</p>
        {error && <p className="form-error" role="alert">{error}</p>}{notice && <p className="resume-success" role="status">{notice}</p>}
        <button className="button button-primary" disabled={saving}>{saving ? 'Saving…' : 'Save target and compare'}</button>
      </form>
      <div className="career-block" aria-live="polite"><h3>Explainable skill match</h3>{workspace.match ? <>
        <p className="career-score">{workspace.match.score}% <span>of listed requirements have matching extracted skills</span></p>
        <p className="field-hint">Score = matching skill names ÷ {workspace.match.required_count} listed requirements. This is a simple exact-name comparison for your review, not an assessment of eligibility or employability.</p>
        <div className="career-grid"><div className="career-card"><h4>Matched skills</h4>{workspace.match.matched.length ? workspace.match.matched.map((item) => <details key={item.requirement}><summary>{item.requirement}</summary><ul>{item.evidence.map((evidence, index) => <li key={index}>{evidence.text}</li>)}</ul></details>) : <p>No exact matches found.</p>}</div><div className="career-card"><h4>Skills to review</h4><p className="field-hint">These requirements were not found by name in your extracted skills. This does not mean you lack them.</p>{workspace.match.gaps.length ? <ul>{workspace.match.gaps.map((gap) => <li key={gap}>{gap}</li>)}</ul> : <p>All listed skills matched.</p>}</div></div>
      </> : <p className="field-hint">Save a target and run current skill extraction to see your comparison.</p>}</div>
      </div>
    </>}
  </section>
}

export { CareerWorkspace }
