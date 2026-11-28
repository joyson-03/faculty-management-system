from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from academics.models import Feedback, Marksheet
from workflow.models import Notification

pytestmark = pytest.mark.django_db


def slot(hours=0, length=1):
    start = (timezone.now() + timedelta(days=1)).replace(minute=0, second=0, microsecond=0) + timedelta(hours=hours)
    return start.isoformat(), (start + timedelta(hours=length)).isoformat()


def test_faculty_schedule_is_always_owned_by_caller(as_user, faculty, faculty2, course, student):
    start, end = slot()
    res = as_user(faculty.user).post(
        "/api/schedules/",
        {"faculty": faculty2.id, "course": course.id, "room": "B-1", "start": start, "end": end}, format="json",
    )
    assert res.status_code == 201, res.data
    assert res.data["faculty"] == faculty.id  # spoofing another owner has no effect
    assert Notification.objects.filter(user=student.user, title="Lecture scheduled").exists()


def test_schedule_conflicts_are_rejected(as_user, faculty, faculty2, course):
    start, end = slot()
    body = {"course": course.id, "room": "B-1", "start": start, "end": end}
    assert as_user(faculty.user).post("/api/schedules/", body, format="json").status_code == 201
    same_faculty = as_user(faculty.user).post("/api/schedules/", {**body, "room": "B-2"}, format="json")
    assert same_faculty.status_code == 400 and "start" in same_faculty.data
    same_room = as_user(faculty2.user).post("/api/schedules/", body, format="json")
    assert same_room.status_code == 400 and "room" in same_room.data
    later_start, later_end = slot(hours=3)
    ok = as_user(faculty2.user).post("/api/schedules/", {**body, "start": later_start, "end": later_end}, format="json")
    assert ok.status_code == 201


def test_schedule_end_must_follow_start(as_user, faculty, course):
    start, end = slot()
    res = as_user(faculty.user).post("/api/schedules/", {"course": course.id, "room": "A", "start": end, "end": start}, format="json")
    assert res.status_code == 400


def test_faculty_cannot_modify_someone_elses_schedule(as_user, faculty, faculty2, course):
    start, end = slot()
    created = as_user(faculty.user).post("/api/schedules/", {"course": course.id, "room": "A", "start": start, "end": end}, format="json")
    res = as_user(faculty2.user).delete(f"/api/schedules/{created.data['id']}/")
    assert res.status_code == 403


def test_students_cannot_write_and_only_see_their_year(as_user, student, senior_student, faculty, course, dept):
    start, end = slot()
    as_user(faculty.user).post("/api/schedules/", {"course": course.id, "room": "A", "start": start, "end": end}, format="json")
    assert as_user(student.user).get("/api/schedules/").data["count"] == 1
    assert as_user(senior_student.user).get("/api/schedules/").data["count"] == 0
    denied = as_user(student.user).post("/api/schedules/", {"course": course.id, "room": "Z", "start": start, "end": end}, format="json")
    assert denied.status_code == 403


def test_marksheet_upload_and_authorised_download(as_user, faculty, student, senior_student, course):
    csv = SimpleUploadedFile("results.csv", b"roll,marks\n1,90\n", content_type="text/csv")
    res = as_user(faculty.user).post(
        "/api/marksheets/", {"course": course.id, "description": "Mid-term", "file": csv}, format="multipart",
    )
    assert res.status_code == 201, res.data
    assert "file" not in res.data and res.data["has_file"] is True
    obj = Marksheet.objects.get()
    assert "results" not in obj.file.name  # stored under a random name
    assert obj.original_filename == "results.csv"

    ok = as_user(student.user).get(f"/api/marksheets/{obj.id}/download/")
    assert ok.status_code == 200
    assert b"".join(ok.streaming_content) == b"roll,marks\n1,90\n"
    assert "results.csv" in ok["Content-Disposition"]
    assert as_user(senior_student.user).get(f"/api/marksheets/{obj.id}/download/").status_code == 404


def test_upload_validation_rejects_bad_extension_and_size(as_user, faculty, course, settings):
    bad = SimpleUploadedFile("shell.exe", b"MZ", content_type="application/octet-stream")
    res = as_user(faculty.user).post("/api/marksheets/", {"course": course.id, "file": bad}, format="multipart")
    assert res.status_code == 400 and "file" in res.data
    settings.MAX_UPLOAD_MB = 0
    big = SimpleUploadedFile("big.csv", b"x" * 10, content_type="text/csv")
    res = as_user(faculty.user).post("/api/marksheets/", {"course": course.id, "file": big}, format="multipart")
    assert res.status_code == 400


def test_publication_download_path_traversal_is_not_possible(as_user, faculty, student):
    pdf = SimpleUploadedFile("../../etc/passwd.pdf", b"%PDF-1.4", content_type="application/pdf")
    res = as_user(faculty.user).post(
        "/api/publications/",
        {"title": "T", "authors": "A", "journal_name": "J", "publish_date": "2026-01-01", "file": pdf}, format="multipart",
    )
    assert res.status_code == 201, res.data
    from academics.models import Publication
    assert ".." not in Publication.objects.get().file.name
    assert as_user(student.user).get(f"/api/publications/{res.data['id']}/download/").status_code == 200


def test_allocation_requires_matching_department(as_user, hod, other_dept, course):
    from .conftest import make_faculty
    outsider = make_faculty("anita", other_dept)
    res = as_user(hod.user).post(
        "/api/allocations/", {"faculty": outsider.id, "course": course.id, "academic_term": "2026-27 S1"}, format="json",
    )
    assert res.status_code == 400


def test_feedback_is_student_only_and_unique(as_user, student, faculty, course):
    body = {"faculty": faculty.id, "course": course.id, "rating": 5, "comment": "Clear lectures"}
    assert as_user(faculty.user).post("/api/feedback/", body, format="json").status_code == 403
    assert as_user(student.user).post("/api/feedback/", body, format="json").status_code == 201
    assert as_user(student.user).post("/api/feedback/", body, format="json").status_code == 400
    assert as_user(student.user).post("/api/feedback/", {**body, "rating": 9}, format="json").status_code == 400
    assert Feedback.objects.count() == 1
    assert as_user(faculty.user).get("/api/feedback/").data["count"] == 1


def test_feedback_summary_for_admin_only(as_user, admin_user, student, faculty, course):
    as_user(student.user).post("/api/feedback/", {"faculty": faculty.id, "course": course.id, "rating": 4}, format="json")
    res = as_user(admin_user).get("/api/feedback/summary/")
    assert res.status_code == 200 and res.data[0]["average_rating"] == 4
    assert as_user(faculty.user).get("/api/feedback/summary/").status_code == 403
