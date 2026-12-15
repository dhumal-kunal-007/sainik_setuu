# Database foundation

PostgreSQL is the intended shared development/production database. Local Python development may use SQLite for convenience; Docker Compose configures PostgreSQL. The currently implemented schema contains:

- `accounts.User`: UUID primary key, unique email login, display name, optional phone, server-owned role, Django permission relationships, status flags, and timestamps.
- `accounts.ProfessionalProfile`: one user-owned workspace profile for recruiters or consultants, containing organization, title, expertise, location, and a short biography.
- `veterans.VeteranProfile`: one-to-one with User, service and location details, responsibility/equipment experience, education/training/certifications, self-described skills, derived detail progress, backend-controlled identity completion/timestamp, and explicit unified-profile confirmation/source/timestamp. A selected resume is a nullable relation; resume is not required for profile completion.
- `veterans.ResumeDocument`: user-owned resume file reference, original filename, size, extracted text, parse state, and upload timestamp. The file is stored under private media storage and is not exposed through a public URL.
- `veterans.SkillExtraction`: one structured, validated skill/experience extraction per veteran profile, including source fingerprint, engine version, evidence-backed JSON result, and completion timestamp. A changed source profile is reported as stale rather than silently reusing old extraction data.
- `careers.CareerTarget`: one user-owned target role with an optional description and a list of skill requirements. Comparisons are calculated from the current extraction rather than stored as hiring decisions.
- Django auth/admin/session tables and SimpleJWT refresh-token blacklist tables.

All user-owned profile reads and writes use the authenticated user relation. Profile progress is derived from completed profile sections; confirmation is stored with its timestamp and reset when profile details change. Migrations are kept in each Django app’s `migrations/` folder.

For local PostgreSQL, copy `.env.local.example` to `.env.local`, set the connection values, create the named database, and run `python backend/manage.py migrate`. Environment variables override the local file; `DATABASE_URL`, when set, takes precedence over the individual PostgreSQL settings. Never commit the password file. Django migrations create and maintain the application and framework tables.

Planned schema for later phases is documented in the architecture response and will be added alongside implementation: documents, verification cases, skills and evidence, reviewed mappings, career paths, jobs and match snapshots, learning, consultations, applications, notifications, and audit events.
