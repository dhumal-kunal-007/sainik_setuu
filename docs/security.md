# Security foundation

- Django owns authorization and validation; frontend route hiding is never an authorization control.
- Password validation, secure middleware, JSON-only API rendering, restrictive CORS defaults, and non-debug settings are configured as a starting point.
- Future uploads must be validated by content and size, malware-scanned, stored privately, and served only through short-lived authorized access.
- Verification decisions remain human decisions. AI/OCR output is evidence for review, not a decision.
- Login uses short-lived JWT access tokens with rotating refresh tokens and server-side refresh-token revocation. The browser keeps tokens in tab-scoped session storage and the API limits anonymous and authenticated request rates.
- Do not put secrets in source control. `.env.example` contains local development values only.
- Before production: set a strong secret, `DEBUG=false`, TLS, production hosts, secure cookies, managed secrets, backups, rate limits, audit logging, and retention controls.
