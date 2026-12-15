# API reference (implemented routes)

All application endpoints are under `/api/v1/`, return JSON, and use bearer JWT authentication unless marked public. Validation errors use `{ "success": false, "error": { "code": "...", "message": "...", "fields": {} } }`.

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/api/health/` | Public | API health probe. |
| POST | `/api/v1/auth/register/` | Public, throttled | Create a veteran account; role is always assigned by the server. |
| POST | `/api/v1/auth/register/recruiter/` | Public, throttled | Create a recruiter account; cannot assign staff or administrator privileges. |
| POST | `/api/v1/auth/register/consultant/` | Public, throttled | Create a consultant account; cannot assign staff or administrator privileges. |
| POST | `/api/v1/auth/token/` | Public, throttled | Email/password login; returns access and refresh JWTs. |
| POST | `/api/v1/auth/token/refresh/` | Public, throttled | Rotate refresh token and issue a new access token. |
| POST | `/api/v1/auth/logout/` | Public, token required in body | Revoke the submitted refresh token. |
| GET | `/api/v1/auth/me/` | Authenticated | Return the current account. |
| GET/PATCH | `/api/v1/auth/workspace/` | Authenticated recruiter or consultant | Read or update the caller's professional profile. |
| GET | `/api/v1/auth/admin-dashboard/` | Administrator with staff access | Read aggregate counts of accounts by role. |
| GET | `/api/v1/veteran/profile/` | Authenticated veteran | Load/create the caller’s profile. |
| PATCH | `/api/v1/veteran/profile/` | Authenticated veteran | Validate/save profile progress and set backend completion when service branch and career interest are present. |
| POST | `/api/v1/veteran/profile/confirm/` | Authenticated veteran | Confirm the unified career profile from the guided builder or one of the caller's text-extractable resumes. |
| GET | `/api/v1/veteran/profile/skill-extraction/` | Authenticated veteran | Read the saved extraction state (`profile_required`, `not_started`, `stale`, or `completed`) and structured result. |
| POST | `/api/v1/veteran/profile/skill-extraction/` | Authenticated veteran | Extract and persist evidence-backed skills, service experience, education, certifications, training, achievements, and keywords from the confirmed career profile. Re-running refreshes the result. |
| GET | `/api/v1/veteran/resumes/` | Authenticated veteran | List the caller's private resume records and extracted-text previews. |
| POST | `/api/v1/veteran/resumes/` | Authenticated veteran, multipart | Validate, privately store, and extract text from a PDF or DOCX resume. |
| DELETE | `/api/v1/veteran/resumes/{uuid}/` | Authenticated veteran | Delete the caller's resume record and stored file. |
| GET | `/api/v1/career/workspace/` | Authenticated veteran | Read civilian descriptions, example career paths, the saved target, and its advisory skill comparison. |
| PUT | `/api/v1/career/target/` | Authenticated veteran | Save a personal target title, optional description, and 1–30 skill requirements. |

Registration fields: `display_name`, `email`, `password`, and optional `phone_number`. The backend validates email/password, normalizes the email and phone, applies password hashing, and derives the role from the registration endpoint rather than submitted fields. Administrator accounts cannot be created through public registration. Recruiter and consultant accounts are self-declared, unverified and cannot access veteran profiles. Passwords and tokens are never included in account responses.

The profile endpoint accepts service and location fields plus smart-builder details: `responsibility_notes`, `supervises_people`, `team_size`, `equipment_used`, experience booleans, `self_described_skills`, `education_level`, `education_details`, `military_training`, and `certifications`. Dates use ISO `YYYY-MM-DD`; an end date before the start date is rejected. `profile_completed` and its timestamp are backend-controlled and require service branch plus career interest. Profile edits clear prior career-profile confirmation. The endpoint always scopes to the authenticated user and rejects non-veteran roles.

Career profile confirmation accepts `{ "source": "builder" }` or `{ "source": "resume", "resume_id": "<uuid>" }`. Resume confirmation requires a resume owned by the caller with extracted text. Both source paths converge on the veteran's single `VeteranProfile`; the selected source is stored there. The builder path also requires service role or responsibility notes.

Skill extraction requires a completed and confirmed unified career profile. It uses the private SainikSetu NLP taxonomy (`sainiksetu-taxonomy-v1`), retains evidence snippets for each suggested skill, and validates the generated structure before storing it. It runs locally without sending profile or resume text to an external AI provider. The result is fingerprinted against its source; profile changes make it stale and require re-extraction. Suggestions must be reviewed by the veteran.

Resume upload uses `multipart/form-data` with the field `file`. PDF and DOCX are accepted up to 8 MB; extension and file signatures are checked. PDF extraction supports up to 40 pages; DOCX paragraphs are extracted. Files are stored in private media storage and are never served as public media URLs. Image-only/scanned PDFs are retained with `needs_ocr`; OCR is not implemented yet. Extracted text is for user review and does not automatically modify profile fields. A veteran may keep up to five resume files.

Career paths are local examples, not vacancies. The veteran may edit a suggested target or enter a role and requirements. The score is the percentage of distinct target requirements whose names match extracted skill names, ignoring case and whitespace. Unmatched requirements mean no exact matching evidence was found, not that the veteran lacks the skill. Results are withheld until the confirmed profile has a current extraction; they are not used for hiring decisions.
