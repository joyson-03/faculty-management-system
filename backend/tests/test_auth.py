import pytest
from rest_framework.test import APIClient

from .conftest import PASSWORD

pytestmark = pytest.mark.django_db


def test_login_returns_tokens_and_user(faculty):
    res = APIClient().post("/api/auth/login/", {"username": "suresh", "password": PASSWORD}, format="json")
    assert res.status_code == 200
    assert {"access", "refresh", "user"} <= set(res.data)
    assert res.data["user"]["role"] == "FACULTY"


def test_login_rejects_wrong_password(faculty):
    res = APIClient().post("/api/auth/login/", {"username": "suresh", "password": "nope"}, format="json")
    assert res.status_code == 401


def test_api_requires_authentication():
    assert APIClient().get("/api/faculty/").status_code == 401
    assert APIClient().get("/api/dashboard/").status_code == 401


def test_logout_blacklists_refresh_token(faculty):
    client = APIClient()
    tokens = client.post("/api/auth/login/", {"username": "suresh", "password": PASSWORD}, format="json").data
    assert client.post("/api/auth/logout/", {"refresh": tokens["refresh"]}, format="json").status_code == 204
    assert client.post("/api/auth/refresh/", {"refresh": tokens["refresh"]}, format="json").status_code == 401


def test_me_endpoint(as_user, faculty):
    res = as_user(faculty.user).get("/api/auth/me/")
    assert res.status_code == 200
    assert res.data["faculty_id"] == faculty.id


def test_change_password(as_user, faculty):
    client = as_user(faculty.user)
    bad = client.post("/api/auth/change-password/", {"old_password": "wrong", "new_password": "An0ther-Strong-Pass"}, format="json")
    assert bad.status_code == 400
    weak = client.post("/api/auth/change-password/", {"old_password": PASSWORD, "new_password": "12345678"}, format="json")
    assert weak.status_code == 400
    ok = client.post("/api/auth/change-password/", {"old_password": PASSWORD, "new_password": "An0ther-Strong-Pass"}, format="json")
    assert ok.status_code == 204
    faculty.user.refresh_from_db()
    assert faculty.user.check_password("An0ther-Strong-Pass")


def test_health_endpoint_is_public():
    assert APIClient().get("/api/health/").json() == {"status": "ok"}
