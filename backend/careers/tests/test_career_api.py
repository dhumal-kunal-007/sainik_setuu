import pytest
from rest_framework.test import APIClient

from accounts.models import User

pytestmark = pytest.mark.django_db


def veteran_client(email="career@example.com"):
    user = User.objects.create_user(email=email, password="Some-Strong-Password!2026")
    client = APIClient()
    client.force_authenticate(user)
    return user, client


def extracted_client():
    user, client = veteran_client()
    assert client.patch("/api/v1/veteran/profile/", {
        "service_branch": "army", "service_role": "Logistics coordinator",
        "career_interest": "Supply chain", "responsibility_notes": "Coordinated logistics and inventory.",
    }, format="json").status_code == 200
    assert client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json").status_code == 200
    assert client.post("/api/v1/veteran/profile/skill-extraction/", {}, format="json").status_code == 201
    return user, client


def test_career_endpoints_require_a_veteran_account():
    client = APIClient()
    assert client.get("/api/v1/career/workspace/").status_code == 401
    recruiter = User.objects.create_user(email="recruiter-career@example.com", password="Some-Strong-Password!2026", role=User.Role.RECRUITER)
    client.force_authenticate(recruiter)
    assert client.get("/api/v1/career/workspace/").status_code == 403
    assert client.put("/api/v1/career/target/", {}, format="json").status_code == 403


def test_career_workspace_translates_suggests_and_explains_match():
    _, client = extracted_client()
    saved = client.put("/api/v1/career/target/", {
        "title": "My target", "description": "An example role", "required_skills": ["LOGISTICS coordination", "Inventory management", "Reporting", "reporting"],
    }, format="json")
    assert saved.status_code == 200
    workspace = client.get("/api/v1/career/workspace/").json()["data"]
    assert workspace["extraction_status"] == "completed"
    assert workspace["suggestions"][0]["id"] == "logistics"
    assert any(item["skill"] == "Logistics coordination" and item["evidence"] for item in workspace["translations"])
    assert workspace["target"]["title"] == "My target"
    assert workspace["match"]["score"] == 67
    assert workspace["match"]["required_count"] == 3
    assert workspace["match"]["gaps"] == ["Reporting"]
    assert workspace["match"]["matched"][0]["evidence"]


def test_career_target_is_private_and_validation_is_enforced():
    _, first = veteran_client()
    assert first.put("/api/v1/career/target/", {"title": "Role", "required_skills": []}, format="json").status_code == 400
    assert first.put("/api/v1/career/target/", {"title": "Role", "required_skills": ["Reporting"]}, format="json").status_code == 200
    _, second = veteran_client("other-career@example.com")
    assert second.get("/api/v1/career/workspace/").json()["data"]["target"] is None
    assert second.put("/api/v1/career/target/", {"title": "Other role", "required_skills": ["Training"]}, format="json").status_code == 200
    assert first.get("/api/v1/career/workspace/").json()["data"]["target"]["title"] == "Role"


def test_changed_profile_requires_new_extraction_before_matching():
    _, client = extracted_client()
    client.put("/api/v1/career/target/", {"title": "Role", "required_skills": ["Logistics coordination"]}, format="json")
    client.patch("/api/v1/veteran/profile/", {"responsibility_notes": "Managed equipment maintenance."}, format="json")
    data = client.get("/api/v1/career/workspace/").json()["data"]
    assert data["extraction_status"] == "profile_required"
    assert data["match"] is None
    client.post("/api/v1/veteran/profile/confirm/", {"source": "builder"}, format="json")
    data = client.get("/api/v1/career/workspace/").json()["data"]
    assert data["extraction_status"] == "stale"
    assert data["match"] is None
