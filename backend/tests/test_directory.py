import pytest

from directory.models import FacultyProfile

pytestmark = pytest.mark.django_db

NEW_FACULTY = {
    "username": "priya", "email": "priya@example.edu", "first_name": "Priya", "last_name": "N",
    "password": "Very-Str0ng-Pass!", "experience_years": 4, "qualification": "M.Tech",
}


def test_admin_creates_faculty_with_hashed_password(as_user, admin_user, dept):
    res = as_user(admin_user).post("/api/faculty/", {**NEW_FACULTY, "department": dept.id}, format="json")
    assert res.status_code == 201, res.data
    assert "password" not in res.data
    profile = FacultyProfile.objects.get(pk=res.data["id"])
    assert profile.user.password != NEW_FACULTY["password"]
    assert profile.user.check_password(NEW_FACULTY["password"])
    assert profile.user.role == "FACULTY"


def test_weak_password_and_duplicate_username_rejected(as_user, admin_user, dept, faculty):
    client = as_user(admin_user)
    weak = client.post("/api/faculty/", {**NEW_FACULTY, "department": dept.id, "password": "12345"}, format="json")
    assert weak.status_code == 400 and "password" in weak.data
    dup = client.post("/api/faculty/", {**NEW_FACULTY, "department": dept.id, "username": "SURESH"}, format="json")
    assert dup.status_code == 400 and "username" in dup.data


def test_student_and_faculty_cannot_create_faculty(as_user, student, faculty, dept):
    for user in (student.user, faculty.user):
        res = as_user(user).post("/api/faculty/", {**NEW_FACULTY, "department": dept.id}, format="json")
        assert res.status_code == 403


def test_faculty_can_edit_only_self_and_not_restricted_fields(as_user, faculty, faculty2, other_dept):
    client = as_user(faculty.user)
    assert client.patch(f"/api/faculty/{faculty2.id}/", {"phone": "9999999999"}, format="json").status_code == 403
    res = client.patch(
        f"/api/faculty/{faculty.id}/",
        {"phone": "9876543210", "department": other_dept.id, "role": "HOD", "designation": "Dean"},
        format="json",
    )
    assert res.status_code == 200, res.data
    faculty.refresh_from_db()
    faculty.user.refresh_from_db()
    assert faculty.phone == "9876543210"
    assert faculty.department_id != other_dept.id  # silently ignored
    assert faculty.user.role == "FACULTY"
    assert faculty.designation == ""


def test_students_only_see_themselves(as_user, student, senior_student, faculty):
    res = as_user(student.user).get("/api/students/")
    assert [r["id"] for r in res.data["results"]] == [student.id]
    assert as_user(faculty.user).get("/api/students/").data["count"] == 2


def test_delete_faculty_removes_login_account(as_user, admin_user, faculty):
    user_id = faculty.user_id
    assert as_user(admin_user).delete(f"/api/faculty/{faculty.id}/").status_code == 204
    from django.contrib.auth import get_user_model
    assert not get_user_model().objects.filter(pk=user_id).exists()


def test_search_input_is_not_injectable(as_user, admin_user, faculty):
    res = as_user(admin_user).get("/api/faculty/", {"search": "' OR 1=1 --"})
    assert res.status_code == 200
    assert res.data["count"] == 0
