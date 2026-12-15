from pathlib import Path
import textwrap


OUT = Path(__file__).with_name("SainikSetu_Project_Summary.pdf")
W, H = 612, 792
pages = []


def esc(value):
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def make_page(title, subtitle, sections):
    ops = ["0.98 0.98 0.95 rg", f"0 0 {W} {H} re f", "0.07 0.19 0.15 rg", f"0 680 {W} 112 re f"]

    def draw(text, x, y, size=10, font="F1", color=(0.12, 0.20, 0.17)):
        r, g, b = color
        ops.extend([f"{r} {g} {b} rg", "BT", f"/{font} {size} Tf", f"1 0 0 1 {x} {y} Tm", f"({esc(text)}) Tj", "ET"])

    draw("SAINIKSETU  /  PROJECT BRIEF", 42, 758, 8, "F2", (0.83, 0.67, 0.35))
    draw(title, 42, 717, 25, "F2", (0.98, 0.98, 0.95))
    draw(subtitle, 42, 694, 10, "F1", (0.83, 0.86, 0.82))
    ops.extend(["0.83 0.67 0.35 rg", "42 679 528 2 re f"])
    y = 657

    for heading, paragraphs in sections:
        draw(heading, 42, y, 13, "F2", (0.07, 0.19, 0.15))
        y -= 20
        for paragraph in paragraphs:
            bullet = paragraph.startswith("- ")
            value = paragraph[2:] if bullet else paragraph
            lines = textwrap.wrap(value, width=93, subsequent_indent="    ") or [""]
            for index, line in enumerate(lines):
                prefix = "  - " if bullet and index == 0 else "    " if bullet else ""
                draw(prefix + line, 48 if bullet else 42, y, 9)
                y -= 13
            y -= 4
        y -= 8

    if y < 48:
        raise ValueError(f"Content overflows page {len(pages) + 1}: y={y}")

    draw("SAINIKSETU  |  DEVELOPMENT SUMMARY  |  09 OCT 2026", 42, 26, 7, "F1", (0.48, 0.53, 0.49))
    draw(f"{len(pages) + 1:02d}", 554, 26, 8, "F2", (0.83, 0.67, 0.35))
    pages.append("\n".join(ops))


make_page("A career bridge built around service", "Project overview  |  Current build: profile completion + dashboard flow", [
    ("Purpose", [
        "SainikSetu is a veteran-focused career transition hub. It helps veterans describe their service experience, connect it to civilian work, find skill-development options, and move toward employment.",
        "The product is designed for veterans with different education levels and different levels of comfort with resumes and civilian hiring language. The experience should stay simple while the software handles complexity behind the scenes.",
    ]),
    ("Product journey", [
        "Identity and service profile -> resume upload or guided profile builder -> unified career profile -> skill extraction and military-to-civilian translation -> career paths -> job matching with reasons and skill gaps -> learning or consultation -> readiness -> resume/interview preparation -> applications -> recruiter outcomes and feedback.",
    ]),
    ("Users", [
        "Primary planned roles are Veteran, Recruiter/Employer, Admin, and Career Consultant. The API, rather than frontend route visibility alone, must enforce permissions.",
        "Key principle: AI may assist with extraction, translation, explanation, recommendations, and coaching. People retain control over profile confirmation and hiring decisions.",
    ]),
    ("What is implemented now", [
        "A responsive landing page, veteran registration/login, JWT-backed sessions, backend-computed profile completion, onboarding success, and a protected dashboard. The dashboard gates the exact approved choice: resume parser path or no-resume Smart Profile Builder path.",
        "The Smart Profile Builder saves and confirms user-entered facts. PDF/DOCX resumes are validated, privately stored, duplicate-checked, text-extracted, reviewable, and linked to the same VeteranProfile only after user confirmation. A private, evidence-based NLP stage now extracts skills and service experience from the confirmed profile or selected resume; the dashboard displays results for review. The UI supports English, Hindi, and Marathi.",
    ]),
])

make_page("Technology stack and rationale", "A small, familiar stack chosen for a buildable modular monolith", [
    ("Frontend", [
        "React 19 builds reusable interactive pages; TypeScript provides static type checks; Vite serves the development app and creates production bundles.",
        "React Router handles routes. Tailwind CSS supports responsive styling. Lucide React supplies icons. This avoids adopting a heavy UI suite before the design needs one.",
    ]),
    ("Backend and API", [
        "Django 5.2.17 provides a mature application framework, ORM, validation, and security building blocks. Django REST Framework exposes JSON APIs. SimpleJWT handles short-lived access tokens, refresh, and revocation.",
        "The backend is a modular monolith: one deployable application with separate domain apps. It is easier to operate and demonstrate than premature microservices, while keeping boundaries that can evolve later.",
    ]),
    ("Data and background processing", [
        "SQLite is used for quick local development. PostgreSQL is configured for Docker/shared and production use. Choose PostgreSQL for concurrent users and real deployments.",
        "Redis and Celery are configured in the Docker setup for future long-running work such as document extraction. Those workflows are not implemented yet.",
    ]),
    ("Development and quality tools", [
        "Docker Compose can run the frontend, Django backend, PostgreSQL, and Redis together. Direct PowerShell commands are a simpler local option.",
        "Pytest and pytest-django cover backend behavior; Ruff checks Python style; TypeScript and ESLint check frontend code. Current automated checks pass: 17 backend tests, Django checks, migration consistency, frontend typecheck, lint, and production build.",
    ]),
    ("Why not more software?", [
        "Kubernetes, Kafka, separate microservices, and paid AI providers add setup, cost, and operational work. None is necessary for the current phase. Add technology when a concrete workload or measured limit justifies it.",
    ]),
])

make_page("Application design and current workflows", "What the code does today and where later modules connect", [
    ("Web experience", [
        "Routes include the landing page, registration, login, protected account, basic onboarding, and veteran-only detailed profile builder. The interface can be switched between English, Hindi, and Marathi. The UI includes loading, error, save, review, and confirmation states.",
        "The builder asks about responsibilities, supervision/team size, equipment, records, logistics, training, maintenance, communications, education, military training, certifications, and self-described skills.",
    ]),
    ("API and profile data", [
        "Authentication endpoints register, sign in, refresh/revoke tokens, and return the current account. The veteran profile API is GET/PATCH at /api/v1/veteran/profile/. Confirmation is POST /api/v1/veteran/profile/confirm/. Skill extraction is GET/POST at /api/v1/veteran/profile/skill-extraction/.",
        "A veteran profile stores service branch/role/dates, locations, career interest, responsibilities, equipment/experience flags, education/training/certifications, skills, completion progress, and confirmation state/time.",
        "Profile data is scoped to the authenticated user. Non-veteran roles cannot use veteran profile endpoints. Editing the profile resets its confirmed state. Confirmation requires service branch, career interest, and a service role or responsibility description.",
    ]),
    ("AI and resume processing status", [
        "Resume ingestion validates extension, MIME type, size, and file signature. It accepts PDF/DOCX up to 8 MB, extracts text, stores files privately, limits the account to five unique files, and allows list/delete/review actions. Image-only PDFs are marked needs_ocr.",
        "The veteran can explicitly select a parsed resume as the unified profile source. The source reference is stored on VeteranProfile; extraction never overwrites structured profile fields. Skill extraction uses a versioned local NLP taxonomy, returns evidence snippets, validates output before persistence, and becomes stale when source profile data changes. It sends no data to an external AI provider. OCR, model-based semantic extraction, and AI matching remain future work.",
    ]),
    ("Security baseline", [
        "JWT authentication, backend role checks, password hashing/validation, throttling, CORS configuration, and structured application logging are present. Development server warnings are expected; runserver is not a production server.",
    ]),
])

make_page("Scalability, efficiency, and next steps", "Suitable foundation, with production work still required", [
    ("Scalability", [
        "The modular monolith is appropriate for an MVP and a final-year engineering project. Django plus PostgreSQL can support meaningful growth when the database, application workers, and deployment are sized and tuned for actual demand.",
        "If a single workload becomes a bottleneck, move that work behind Celery or split a bounded module into a separate service later. Do not split the system before measuring a need.",
    ]),
    ("Efficiency", [
        "For local development, SQLite and two simple dev servers keep setup quick. In production, PostgreSQL handles concurrent writes better; Redis/Celery can keep slow parsing and AI work out of web requests.",
        "The current app has not been load-tested. No traffic capacity or production performance claim should be inferred from passing unit tests or a successful local build.",
    ]),
    ("Roadmap", [
        "The requested plan is incremental: foundation; authentication/RBAC; onboarding; Smart Profile Builder; resume parser; unified profile; AI skill extraction; military-to-civilian translation; career suggestions; jobs; matching/explainability; skill gaps; learning/assessment/readiness; resume/interview preparation; applications; recruiter; admin; consultation; chatbot; feedback; analytics; security/testing/deployment.",
        "Identity completion and the dashboard gate are implemented. Phase 5 has upload validation, private storage, deduplication, and text extraction; phase 7 now has a local evidence-based NLP extraction slice. OCR, semantic model integration, and the later career stages remain. Each phase should be tested, documented, and connected to the veteran career journey before moving ahead.",
    ]),
    ("Operational work before public launch", [
        "Use PostgreSQL, production WSGI/ASGI hosting, secure secrets, HTTPS, backups, monitoring, storage for uploaded documents, and worker deployment. Add privacy/retention controls and load/security testing before accepting real veteran records.",
        "Research PDFs and the project synopsis were supplied as background materials. This summary describes the software built from the product brief; it does not claim that the research PDFs were independently analyzed here.",
    ]),
])

make_page("Run commands", "Dedicated quick-start page  |  Windows PowerShell", [
    ("Backend - Terminal 1", [
        "Open PowerShell and run these commands from the repository root:",
        "cd C:\\Users\\Admin\\Desktop\\SainikSetu",
        ".\\.venv\\Scripts\\python.exe -m pip install -r backend\\requirements.txt",
        ".\\.venv\\Scripts\\python.exe backend\\manage.py migrate",
        ".\\.venv\\Scripts\\python.exe backend\\manage.py runserver 127.0.0.1:8000",
        "Keep this terminal open. API health check: http://127.0.0.1:8000/api/health/",
    ]),
    ("Frontend - Terminal 2", [
        "Open a second PowerShell window. Use npm.cmd because PowerShell may block npm.ps1 under its execution policy:",
        "cd C:\\Users\\Admin\\Desktop\\SainikSetu\\frontend",
        "npm.cmd ci",
        "$env:VITE_API_BASE_URL = \"http://localhost:8000/api\"",
        "npm.cmd run dev",
        "Keep this terminal open. Open the Local URL Vite prints, usually http://localhost:5173/.",
    ]),
    ("Prerequisites and first-run notes", [
        "Install Python 3.13 and Node.js 22 or later. If the virtual environment does not exist, create it from the repository root: py -3.13 -m venv .venv. Activation is optional; the commands above call its Python directly.",
        "If PowerShell says npm.ps1 cannot be loaded, use npm.cmd. Do not change your machine-wide execution policy to run this project.",
        "If port 8000 or 5173 is already in use, stop the previous server with Ctrl+C or choose another port and update the frontend API base URL as needed.",
    ]),
    ("Optional: Docker Compose", [
        "With Docker Desktop installed and running, from the repository root: Copy-Item .env.example .env; docker compose up --build. This starts the configured services. Stop with Ctrl+C, or use docker compose down in another terminal.",
    ]),
    ("Stop local servers", [
        "Press Ctrl+C in the backend terminal and in the frontend terminal.",
    ]),
])


def build_pdf():
    objects = []
    page_ids = []

    def add(obj):
        objects.append(obj)
        return len(objects)

    catalog_id = add(b"")
    pages_id = add(b"")
    font_regular = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font_bold = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")
    for content in pages:
        stream = content.encode("latin-1")
        content_id = add(b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream")
        page_id = add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {W} {H}] /Resources << /Font << /F1 {font_regular} 0 R /F2 {font_bold} 0 R >> >> /Contents {content_id} 0 R >>".encode())
        page_ids.append(page_id)
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode()
    objects[pages_id - 1] = (f"<< /Type /Pages /Kids [{' '.join(f'{item} 0 R' for item in page_ids)}] /Count {len(page_ids)} >>").encode()
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode())
    pdf.extend(f"trailer\n<< /Size {len(objects)+1} /Root {catalog_id} 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    OUT.write_bytes(pdf)


if __name__ == "__main__":
    build_pdf()
    print(f"Created {OUT}")
