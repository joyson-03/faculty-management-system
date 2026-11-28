import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from academics.models import Course
from accounts.models import Role
from directory.models import Department, FacultyProfile, StudentProfile

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!"


@pytest.fixture(autouse=True)
def media_root(settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path / "media"


@pytest.fixture
def dept(db):
    return Department.objects.create(name="Computer Science", code="CSE")


@pytest.fixture
def other_dept(db):
    return Department.objects.create(name="Electronics", code="ECE")


def make_user(username, role, **extra):
    user = User(username=username, email=f"{username}@example.edu", first_name=username.title(), role=role, **extra)
    user.set_password(PASSWORD)
    user.save()
    return user


def make_faculty(username, department, role=Role.FACULTY):
    return FacultyProfile.objects.create(user=make_user(username, role), department=department)


def make_student(username, department, year=1):
    return StudentProfile.objects.create(user=make_user(username, Role.STUDENT), department=department, year=year)


@pytest.fixture
def admin_user(db):
    return make_user("admin", Role.ADMIN, is_staff=True, is_superuser=True)


@pytest.fixture
def hod(dept):
    return make_faculty("hod", dept, Role.HOD)


@pytest.fixture
def faculty(dept):
    return make_faculty("suresh", dept)


@pytest.fixture
def faculty2(dept):
    return make_faculty("john", dept)


@pytest.fixture
def outsider_hod(other_dept):
    return make_faculty("hod_ece", other_dept, Role.HOD)


@pytest.fixture
def student(dept):
    return make_student("alice", dept, year=1)


@pytest.fixture
def senior_student(dept):
    return make_student("bob", dept, year=3)


@pytest.fixture
def course(dept):
    return Course.objects.create(code="CS101", name="Programming", department=dept, year=1)


@pytest.fixture
def as_user():
    def _client(user):
        client = APIClient()
        client.force_authenticate(user)
        return client
    return _client
