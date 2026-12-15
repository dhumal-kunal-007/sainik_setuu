from datetime import date
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
from rest_framework.test import APIClient

from accounts.models import User
from veterans.models import VeteranProfile

pytestmark = pytest.mark.django_db


def test_profile_is_created_for_authenticated_veteran_and_progress_is_saved():
    user = User.objects.create_user(email="profile@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)

    initial = client.get("/api/v1/veteran/profile/")
    assert initial.status_code == 200
    assert initial.json()["data"]["profile"]["completion_percent"] == 0
    assert initial.json()["data"]["profile"]["profile_completed"] is False
    spoofed = client.patch("/api/v1/veteran/profile/", {"profile_completed": True}, format="json")
    assert spoofed.json()["data"]["profile"]["profile_completed"] is False

    saved = client.patch(
        "/api/v1/veteran/profile/",
        {
            "service_branch": "army",
            "service_role": "Communications and equipment support",
            "current_location": "Pune",
            "career_interest": "Operations and logistics",
        },
        format="json",
    )

    assert saved.status_code == 200
    assert saved.json()["data"]["profile"]["completion_percent"] == 29
    assert saved.json()["data"]["profile"]["profile_completed"] is True
    assert saved.json()["data"]["profile"]["profile_completed_at"] is not None
    assert VeteranProfile.objects.get(user=user).service_branch == "army"

    incomplete = client.patch("/api/v1/veteran/profile/", {"career_interest": ""}, format="json")
    assert incomplete.status_code == 200
    assert incomplete.json()["data"]["profile"]["profile_completed"] is False


def test_non_veteran_role_cannot_access_veteran_profile():
    recruiter = User.objects.create_user(
        email="recruiter@example.com", password="Some-Strong-Password!2026", role=User.Role.RECRUITER,
    )
    client = APIClient()
    client.force_authenticate(recruiter)

    assert client.get("/api/v1/veteran/profile/").status_code == 403


def test_service_end_date_cannot_precede_start_date():
    user = User.objects.create_user(email="dates@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)

    response = client.patch(
        "/api/v1/veteran/profile/",
        {"service_start_date": date(2015, 1, 1).isoformat(), "service_end_date": date(2014, 1, 1).isoformat()},
        format="json",
    )

    assert response.status_code == 400
    assert "service_end_date" in response.json()["error"]["fields"]


def test_team_size_must_be_positive_when_supplied():
    user = User.objects.create_user(email="team@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    response = client.patch("/api/v1/veteran/profile/", {"supervises_people": True, "team_size": 0}, format="json")
    assert response.status_code == 400
    assert "team_size" in response.json()["error"]["fields"]


def test_builder_fields_are_saved_and_user_confirms_profile_preview():
    user = User.objects.create_user(email="builder@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    client.patch(
        "/api/v1/veteran/profile/",
        {"service_branch": "army", "service_role": "Logistics", "career_interest": "Supply chain", "supervises_people": True, "team_size": 12, "education_level": "iti"},
        format="json",
    )

    confirmed = client.post("/api/v1/veteran/profile/confirm/")
    assert confirmed.status_code == 200
    assert confirmed.json()["data"]["profile"]["profile_confirmed"] is True
    assert VeteranProfile.objects.get(user=user).team_size == 12

    client.patch("/api/v1/veteran/profile/", {"responsibility_notes": "Maintained supply records."}, format="json")
    assert VeteranProfile.objects.get(user=user).profile_confirmed is False


def make_docx(text="Coordinated logistics and trained a team."):
    content = BytesIO()
    document_xml = f'<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>'
    with ZipFile(content, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("word/document.xml", document_xml)
    return content.getvalue()


def test_veteran_resume_upload_extracts_text_and_delete_removes_private_file(tmp_path):
    user = User.objects.create_user(email="resume@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    client.patch("/api/v1/veteran/profile/", {"service_branch": "army", "career_interest": "Logistics"}, format="json")
    upload = SimpleUploadedFile("service-record.docx", make_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")

    with override_settings(MEDIA_ROOT=tmp_path):
        uploaded = client.post("/api/v1/veteran/resumes/", {"file": upload}, format="multipart")
        assert uploaded.status_code == 201
        resume = user.resume_documents.get()
        assert resume.file.storage.exists(resume.file.name)
        assert "Coordinated logistics" in uploaded.json()["data"]["resume"]["extracted_text_preview"]
        assert client.get("/api/v1/veteran/resumes/").json()["data"]["resumes"][0]["original_filename"] == "service-record.docx"
        duplicate = SimpleUploadedFile("copy.docx", make_docx(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        assert client.post("/api/v1/veteran/resumes/", {"file": duplicate}, format="multipart").status_code == 400
        selected = client.post("/api/v1/veteran/profile/confirm/", {"source": "resume", "resume_id": str(resume.id)}, format="json")
        assert selected.status_code == 200
        assert selected.json()["data"]["profile"]["profile_source"] == "resume"

        other_veteran = User.objects.create_user(email="other-resume@example.com", password="Some-Strong-Password!2026")
        client.force_authenticate(other_veteran)
        assert client.delete(f"/api/v1/veteran/resumes/{resume.id}/").status_code == 404
        assert resume.file.storage.exists(resume.file.name)

        client.force_authenticate(user)
        deleted = client.delete(f"/api/v1/veteran/resumes/{resume.id}/")
        assert deleted.status_code == 200
        assert not VeteranProfile.objects.get(user=user).profile_confirmed
        assert not resume.file.storage.exists(resume.file.name)
        assert not user.resume_documents.exists()


def test_resume_upload_rejects_fake_pdf_and_non_veteran_cannot_list_resumes():
    user = User.objects.create_user(email="fake-resume@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    fake_pdf = SimpleUploadedFile("resume.pdf", b"not a pdf", "application/pdf")
    assert client.post("/api/v1/veteran/resumes/", {"file": fake_pdf}, format="multipart").status_code == 400

    recruiter = User.objects.create_user(email="resume-recruiter@example.com", password="Some-Strong-Password!2026", role=User.Role.RECRUITER)
    client.force_authenticate(recruiter)
    assert client.get("/api/v1/veteran/resumes/").status_code == 403


def test_valid_image_only_pdf_is_saved_and_marked_for_ocr(tmp_path):
    user = User.objects.create_user(email="scanned-resume@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    pdf = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    writer.write(pdf)
    upload = SimpleUploadedFile("scan.pdf", pdf.getvalue(), "application/pdf")

    with override_settings(MEDIA_ROOT=tmp_path):
        response = client.post("/api/v1/veteran/resumes/", {"file": upload}, format="multipart")

    assert response.status_code == 201
    assert response.json()["data"]["resume"]["parse_status"] == "needs_ocr"


def test_text_pdf_upload_can_be_used_for_skill_extraction(tmp_path):
    user = User.objects.create_user(email="pdf-resume@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    client.patch("/api/v1/veteran/profile/", {"service_branch": "army", "career_interest": "Logistics"}, format="json")
    pdf = BytesIO()
    writer = PdfWriter()
    page = writer.add_blank_page(width=300, height=300)
    font = writer._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    }))
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    contents = DecodedStreamObject()
    contents.set_data(b"BT /F1 12 Tf 20 250 Td (Coordinated logistics and trained personnel.) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(contents)
    writer.write(pdf)

    with override_settings(MEDIA_ROOT=tmp_path):
        upload = SimpleUploadedFile("resume.pdf", pdf.getvalue(), "application/pdf")
        response = client.post("/api/v1/veteran/resumes/", {"file": upload}, format="multipart")
        assert response.status_code == 201
        resume = response.json()["data"]["resume"]
        assert resume["parse_status"] == "extracted"
        assert "Coordinated logistics" in resume["extracted_text_preview"]
        assert client.post("/api/v1/veteran/profile/confirm/", {"source": "resume", "resume_id": resume["id"]}, format="json").status_code == 200
        extracted = client.post("/api/v1/veteran/profile/skill-extraction/", {}, format="json")
        assert extracted.status_code == 201
        assert "Logistics coordination" in [skill["name"] for skill in extracted.json()["data"]["result"]["skills"]]


def test_signup_to_profile_completion_and_builder_confirmation_flow():
    client = APIClient()
    signup = client.post("/api/v1/auth/register/", {
        "display_name": "Service Veteran", "email": "flow@example.com", "password": "A-Strong-Password-2026!",
    }, format="json")
    assert signup.status_code == 201
    tokens = client.post("/api/v1/auth/token/", {
        "email": "flow@example.com", "password": "A-Strong-Password-2026!",
    }, format="json").json()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")

    assert client.get("/api/v1/veteran/profile/").json()["data"]["profile"]["profile_completed"] is False
    saved = client.patch("/api/v1/veteran/profile/", {
        "service_branch": "army", "service_role": "Communications", "career_interest": "Technical operations",
    }, format="json")
    assert saved.json()["data"]["profile"]["profile_completed"] is True
    client.patch("/api/v1/veteran/profile/", {"responsibility_notes": "Maintained field communication systems."}, format="json")
    confirmed = client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json")
    assert confirmed.status_code == 200
    assert confirmed.json()["data"]["profile"]["profile_source"] == "builder"


def test_skill_extraction_requires_a_confirmed_career_profile():
    user = User.objects.create_user(email="extract-before-confirm@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)

    response = client.post("/api/v1/veteran/profile/skill-extraction/", {}, format="json")
    assert response.status_code == 400
    assert client.get("/api/v1/veteran/profile/skill-extraction/").json()["data"]["status"] == "profile_required"


def test_confirm_rejects_invalid_resume_id():
    user = User.objects.create_user(email="invalid-resume-id@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    response = client.post("/api/v1/veteran/profile/confirm/", {"source": "resume", "resume_id": "invalid"}, format="json")
    assert response.status_code == 400
    assert "resume_id" in response.json()["error"]["fields"]


def test_skill_extraction_accepts_long_training_and_certification_entries():
    user = User.objects.create_user(email="long-training@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    client.patch("/api/v1/veteran/profile/", {
        "service_branch": "army", "service_role": "Logistics", "career_interest": "Operations",
        "certifications": "C" * 200, "military_training": "T" * 200,
    }, format="json")
    client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json")
    response = client.post("/api/v1/veteran/profile/skill-extraction/", {}, format="json")
    assert response.status_code == 201
    assert response.json()["data"]["result"]["certifications"] == ["C" * 160]
    assert response.json()["data"]["result"]["military_training"] == ["T" * 160]


def test_skill_extraction_is_structured_persisted_and_evidence_grounded():
    user = User.objects.create_user(email="extract-skills@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    client.patch("/api/v1/veteran/profile/", {
        "service_branch": "army",
        "service_role": "Communications technician",
        "service_start_date": date(2010, 1, 1),
        "service_end_date": date(2020, 1, 1),
        "career_interest": "Technical operations",
        "responsibility_notes": "Maintained radio communications systems. Led a team and trained personnel. Reduced equipment downtime by 20%.",
        "self_described_skills": "First aid, troubleshooting",
        "certifications": "First Aid; Advanced Radio Operations",
    }, format="json")
    confirmed = client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json")
    assert confirmed.status_code == 200

    response = client.post("/api/v1/veteran/profile/skill-extraction/", {}, format="json")
    assert response.status_code == 201
    result = response.json()["data"]["result"]
    skills = {skill["name"]: skill for skill in result["skills"]}
    assert "Communications systems" in skills
    assert "Training and mentoring" in skills
    assert skills["Communications systems"]["evidence"]
    assert "Team leadership" in result["transferable_skills"]
    assert "Medical and first aid" in result["domain_knowledge"]
    assert result["experience"]["years_of_service"] == 10.0
    assert result["achievements"] == ["Reduced equipment downtime by 20%."]
    assert result["certifications"] == ["First Aid", "Advanced Radio Operations"]
    assert client.get("/api/v1/veteran/profile/skill-extraction/").json()["data"]["status"] == "completed"


def test_skill_evidence_includes_the_matching_phrase_and_percentage_outcomes():
    user = User.objects.create_user(email="evidence@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    client.patch("/api/v1/veteran/profile/", {
        "service_branch": "army", "service_role": "Service member", "career_interest": "Operations",
        "responsibility_notes": ("Daily duties included preparation and coordination. " * 8)
        + "Coordinated logistics across locations. Managed 20% of the fleet.",
    }, format="json")
    client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json")
    response = client.post("/api/v1/veteran/profile/skill-extraction/", {}, format="json")
    assert response.status_code == 201
    result = response.json()["data"]["result"]
    logistics = next(skill for skill in result["skills"] if skill["name"] == "Logistics coordination")
    assert any("logistics" in evidence["text"].lower() for evidence in logistics["evidence"])
    assert "Managed 20% of the fleet." in result["achievements"]


def test_skill_extraction_becomes_stale_when_profile_changes_and_is_reconfirmed():
    user = User.objects.create_user(email="stale-extraction@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    client.patch("/api/v1/veteran/profile/", {
        "service_branch": "army", "service_role": "Logistics", "career_interest": "Supply chain",
        "responsibility_notes": "Coordinated logistics and managed supply inventory.",
    }, format="json")
    client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json")
    assert client.post("/api/v1/veteran/profile/skill-extraction/", {}, format="json").status_code == 201

    client.patch("/api/v1/veteran/profile/", {"responsibility_notes": "Coordinated logistics and managed warehouse inventory."}, format="json")
    assert client.get("/api/v1/veteran/profile/skill-extraction/").json()["data"]["status"] == "profile_required"
    client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json")
    assert client.get("/api/v1/veteran/profile/skill-extraction/").json()["data"]["status"] == "stale"
