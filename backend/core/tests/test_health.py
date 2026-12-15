import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_health_endpoint_returns_standard_success_payload(client):
    response = client.get(reverse("health"))
    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"status": "ok", "service": "sainiksetu-api"},
        "message": "Service is healthy.",
    }
