import pytest
from rest_framework.test import APIClient

from accounts.models import User

pytestmark = pytest.mark.django_db


def test_registration_always_creates_a_veteran_even_if_role_is_submitted():
    response = APIClient().post(
        "/api/v1/auth/register/",
        {
            "display_name": "Asha Kulkarni",
            "email": "ASHA@example.com",
            "phone_number": "+91 98765 43210",
            "password": "S!nky-2026-Cloud-River-882",
            "role": "admin",
        },
        format="json",
    )

    assert response.status_code == 201
    user = User.objects.get(email="asha@example.com")
    assert user.role == User.Role.VETERAN
    assert user.check_password("S!nky-2026-Cloud-River-882")
    assert "password" not in response.json()["data"]["user"]


def test_duplicate_email_returns_field_error():
    User.objects.create_user(email="asha@example.com", password="Some-Strong-Password!2026")

    response = APIClient().post(
        "/api/v1/auth/register/",
        {"display_name": "Asha", "email": "ASHA@example.com", "password": "Another-Strong-Password!2026"},
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["success"] is False
    assert "email" in response.json()["error"]["fields"]


def test_sign_in_accepts_email_regardless_of_case():
    User.objects.create_user(email="veteran@example.com", password="Some-Strong-Password!2026")
    response = APIClient().post(
        "/api/v1/auth/token/",
        {"email": "Veteran@Example.com", "password": "Some-Strong-Password!2026"},
        format="json",
    )
    assert response.status_code == 200


def test_profile_endpoint_requires_authentication_and_returns_current_user():
    user = User.objects.create_user(email="veteran@example.com", display_name="Veteran", password="Some-Strong-Password!2026")
    client = APIClient()

    assert client.get("/api/v1/auth/me/").status_code == 401
    token = client.post(
        "/api/v1/auth/token/",
        {"email": user.email, "password": "Some-Strong-Password!2026"},
        format="json",
    )
    assert token.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.json()['access']}")
    profile = client.get("/api/v1/auth/me/")

    assert profile.status_code == 200
    assert profile.json()["data"]["user"]["email"] == user.email


def test_invalid_bearer_token_is_rejected():
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Bearer invalid-token")

    response = client.get("/api/v1/auth/me/")

    assert response.status_code == 401
    assert response.json()["success"] is False


def test_refresh_rotates_token_and_logout_blacklists_it():
    user = User.objects.create_user(email="rotate@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    pair = client.post(
        "/api/v1/auth/token/",
        {"email": user.email, "password": "Some-Strong-Password!2026"},
        format="json",
    ).json()

    refreshed = client.post("/api/v1/auth/token/refresh/", {"refresh": pair["refresh"]}, format="json")
    assert refreshed.status_code == 200
    assert refreshed.json()["refresh"] != pair["refresh"]

    logout = client.post("/api/v1/auth/logout/", {"refresh": refreshed.json()["refresh"]}, format="json")
    assert logout.status_code == 200
    rejected = client.post("/api/v1/auth/token/refresh/", {"refresh": refreshed.json()["refresh"]}, format="json")
    assert rejected.status_code == 401


@pytest.mark.parametrize("role", ["recruiter", "consultant"])
def test_professional_registration_is_bound_to_endpoint_and_can_sign_in(role):
    client = APIClient()
    email = f"{role}@example.com"
    signup = client.post(f"/api/v1/auth/register/{role}/", {
        "display_name": "Professional User", "email": email, "password": "Some-Strong-Password!2026",
        "role": "admin", "is_staff": True, "is_superuser": True,
    }, format="json")
    assert signup.status_code == 201
    user = User.objects.get(email=email)
    assert user.role == role
    assert not user.is_staff and not user.is_superuser
    login = client.post("/api/v1/auth/token/", {"email": email, "password": "Some-Strong-Password!2026"}, format="json")
    assert login.status_code == 200
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.json()['access']}")
    assert client.get("/api/v1/auth/me/").json()["data"]["user"]["role"] == role
    assert client.get("/api/v1/auth/workspace/").status_code == 200
    assert client.get("/api/v1/veteran/profile/").status_code == 403
    assert client.get("/api/v1/auth/admin-dashboard/").status_code == 403


def test_professional_workspace_is_private_and_not_available_to_veterans():
    first = User.objects.create_user(email="first-recruiter@example.com", password="Some-Strong-Password!2026", role=User.Role.RECRUITER)
    second = User.objects.create_user(email="second-consultant@example.com", password="Some-Strong-Password!2026", role=User.Role.CONSULTANT)
    veteran = User.objects.create_user(email="workspace-veteran@example.com", password="Some-Strong-Password!2026")
    client = APIClient()
    assert client.get("/api/v1/auth/workspace/").status_code == 401
    client.force_authenticate(first)
    saved = client.patch("/api/v1/auth/workspace/", {"organization": "First Company", "expertise": "Logistics"}, format="json")
    assert saved.status_code == 200
    client.force_authenticate(second)
    assert client.get("/api/v1/auth/workspace/").json()["data"]["profile"]["organization"] == ""
    client.patch("/api/v1/auth/workspace/", {"organization": "Second Practice"}, format="json")
    client.force_authenticate(first)
    assert client.get("/api/v1/auth/workspace/").json()["data"]["profile"]["organization"] == "First Company"
    client.force_authenticate(veteran)
    assert client.get("/api/v1/auth/workspace/").status_code == 403
    assert client.patch("/api/v1/auth/workspace/", {"organization": "Unauthorized"}, format="json").status_code == 403


def test_admin_dashboard_requires_both_admin_role_and_staff_access():
    client = APIClient()
    admin_without_staff = User.objects.create_user(email="no-staff@example.com", password="Some-Strong-Password!2026", role=User.Role.ADMIN)
    staff_without_role = User.objects.create_user(email="staff-veteran@example.com", password="Some-Strong-Password!2026", is_staff=True)
    admin = User.objects.create_superuser(email="admin@example.com", password="Some-Strong-Password!2026")
    assert client.get("/api/v1/auth/admin-dashboard/").status_code == 401
    for user in (admin_without_staff, staff_without_role):
        client.force_authenticate(user)
        assert client.get("/api/v1/auth/admin-dashboard/").status_code == 403
    client.force_authenticate(admin)
    result = client.get("/api/v1/auth/admin-dashboard/")
    assert result.status_code == 200
    assert result.json()["data"]["counts"]["admin"] == 2
    assert client.post("/api/v1/auth/register/admin/", {}, format="json").status_code == 404
