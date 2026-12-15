import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowLeft, ArrowRight, FileText, ShieldCheck, Trash2, Upload } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { authenticatedApi } from '../auth/AuthProvider'
import { LanguageSwitcher, useLanguage } from '../../i18n/LanguageProvider'

type Resume = {
  id: string; original_filename: string; file_size: number
  parse_status: 'extracted' | 'needs_ocr'; extracted_text_preview: string
  is_profile_source: boolean; uploaded_at: string
}
const sizeLabel = (bytes: number) => `${(bytes / (1024 * 1024)).toFixed(2)} MB`

function ResumeUploadPage() {
  const { t } = useLanguage()
  const navigate = useNavigate()
  const inputRef = useRef<HTMLInputElement>(null)
  const [resumes, setResumes] = useState<Resume[]>([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [deleting, setDeleting] = useState('')
  const [pendingDelete, setPendingDelete] = useState('')
  const [selecting, setSelecting] = useState('')
  const [error, setError] = useState('')
  const [listFailed, setListFailed] = useState(false)
  const [notice, setNotice] = useState('')
  const [dragging, setDragging] = useState(false)
  const [selectedFilename, setSelectedFilename] = useState('')

  async function loadResumes() {
    setLoading(true)
    setListFailed(false)
    try {
      const result = await authenticatedApi<{ data: { resumes: Resume[] } }>('/v1/veteran/resumes/')
      setResumes(result.data.resumes)
      setError('')
    } catch (requestError) {
      setListFailed(true)
      setError(requestError instanceof Error ? requestError.message : t('could_not_check'))
    } finally { setLoading(false) }
  }

  useEffect(() => { void loadResumes() }, [])

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const file = inputRef.current?.files?.[0]
    if (!file) { setError(t('choose_resume_first')); return }
    if (file.size > 8 * 1024 * 1024) { setError(t('max_file')); return }
    const body = new FormData()
    body.append('file', file)
    setUploading(true); setError(''); setNotice('')
    try {
      const result = await authenticatedApi<{ data: { resume: Resume }; message: string }>('/v1/veteran/resumes/', { method: 'POST', body })
      setResumes((current) => [result.data.resume, ...current])
      setNotice(result.message)
      if (inputRef.current) inputRef.current.value = ''
      setSelectedFilename('')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('uploading'))
    } finally { setUploading(false) }
  }

  async function remove(resume: Resume) {
    setDeleting(resume.id); setError(''); setNotice('')
    try {
      await authenticatedApi(`/v1/veteran/resumes/${resume.id}/`, { method: 'DELETE' })
      setResumes((current) => current.filter((item) => item.id !== resume.id))
      setPendingDelete('')
      setNotice(t('delete_resume_note'))
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('could_not_check'))
    } finally { setDeleting('') }
  }

  async function useAsCareerProfile(resume: Resume) {
    setSelecting(resume.id); setError(''); setNotice('')
    try {
      await authenticatedApi('/v1/veteran/profile/confirm/', {
        method: 'POST', body: JSON.stringify({ source: 'resume', resume_id: resume.id }),
      })
      navigate('/dashboard')
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : t('could_not_confirm'))
    } finally { setSelecting('') }
  }

  return <main className="onboarding-page">
    <header className="auth-header"><Link className="brand" to="/dashboard"><span className="brand-mark">S</span><span className="brand-name">sainik<span>setu</span></span></Link><div className="auth-header-actions"><LanguageSwitcher /><Link className="save-later" to="/dashboard"><ArrowLeft size={14}/> {t('return_dashboard')}</Link></div></header>
    <section className="onboarding-card resume-upload-card">
      <div className="auth-kicker"><ShieldCheck size={15}/> {t('existing_resume_path')}</div>
      <div className="onboarding-copy"><h1>{t('upload_title')}</h1><p>{t('upload_intro')}</p></div>
      <div className="resume-note"><strong>{t('file_private')}</strong><span>{t('file_private_desc')}</span></div>
      <form className="auth-form onboarding-form" onSubmit={upload}>
        <div className={`resume-dropzone${dragging ? ' is-active' : ''}`} onDragOver={(event) => { event.preventDefault(); setDragging(true) }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); const file = event.dataTransfer.files[0]; if (file && inputRef.current) { const transfer = new DataTransfer(); transfer.items.add(file); inputRef.current.files = transfer.files; setSelectedFilename(file.name) } }}><Upload size={20}/><label htmlFor="resume-file">{t('drop_resume')} <span>{t('browse_files')}</span></label><input ref={inputRef} id="resume-file" name="file" type="file" accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document" onChange={(event) => setSelectedFilename(event.target.files?.[0]?.name ?? '')}/>{selectedFilename && <small>{selectedFilename}</small>}</div>
        <p className="field-hint">{t('max_file')}</p>
        {error && <p className="form-error" role="alert">{error}</p>}{notice && <p className="resume-success" role="status">{notice}</p>}
        <div className="onboarding-actions"><button type="submit" className="button button-primary" disabled={uploading || resumes.length >= 5}>{uploading ? t('uploading') : resumes.length >= 5 ? t('resume_limit') : <><Upload size={15}/> {t('upload_resume_action')}</>}</button></div>
        {uploading && <div className="resume-upload-progress" role="status"><span>{t('upload_extract')}</span><div className="progress-track"><span/></div></div>}
      </form>
      <div className="resume-list-heading"><h2>{t('saved_resumes')}</h2><span>{resumes.length}/5</span></div>
      {loading ? <p className="field-hint" aria-live="polite">{t('saved_resumes')}…</p> : listFailed ? <div className="resume-empty"><FileText size={19}/><span>{t('could_not_check')}</span><button type="button" className="back-link" onClick={() => void loadResumes()}>{t('retry')}</button></div> : resumes.length === 0 ? <div className="resume-empty"><FileText size={19}/><span>{t('no_resume_uploaded')}</span></div> : <ul className="resume-list">{resumes.map((resume) => <li key={resume.id} className="resume-item">
        <div className="resume-file-icon"><FileText size={17}/></div><div className="resume-file-info"><strong>{resume.original_filename}</strong><span>{sizeLabel(resume.file_size)} · {resume.parse_status === 'extracted' ? t('text_for_review') : t('scanned_needs_ocr')}</span></div>
        {pendingDelete === resume.id ? <div className="resume-delete-confirm"><button type="button" onClick={() => remove(resume)} disabled={deleting === resume.id}>{deleting === resume.id ? t('deleting') : t('delete')}</button><button type="button" onClick={() => setPendingDelete('')} disabled={deleting === resume.id}>{t('cancel')}</button></div> : <button type="button" className="resume-delete" aria-label={`${t('delete')} ${resume.original_filename}`} onClick={() => setPendingDelete(resume.id)}><Trash2 size={16}/></button>}
        {resume.extracted_text_preview && <details className="resume-preview"><summary>{t('review_text')}</summary><pre>{resume.extracted_text_preview}</pre></details>}
        {resume.is_profile_source ? <span className="resume-linked-label">{t('linked_career_profile')}</span> : resume.parse_status === 'extracted' && <button type="button" className="button button-secondary resume-use-button" onClick={() => useAsCareerProfile(resume)} disabled={Boolean(selecting)}>{selecting === resume.id ? t('linking') : t('use_as_profile')}</button>}
      </li>)}</ul>}
      <div className="resume-next-steps"><strong>{t('continue_flow')}</strong><Link className="button button-primary" to="/dashboard">{t('return_dashboard')} <ArrowRight size={15}/></Link><Link className="button button-secondary" to="/profile-builder">{t('no_resume_builder')}</Link></div>
      <p className="onboarding-privacy">{t('delete_resume_note')}</p>
    </section>
  </main>
}

export { ResumeUploadPage }
