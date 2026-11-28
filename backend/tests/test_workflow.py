import pytest

from workflow.models import LeaveRequest, Notification

pytestmark = pytest.mark.django_db

LEAVE = {"leave_type": "SICK", "start_date": "2026-12-01", "end_date": "2026-12-03", "reason": "Fever"}


def test_leave_approval_flow_notifies_everyone(as_user, faculty, hod, admin_user):
    created = as_user(faculty.user).post("/api/leaves/", LEAVE, format="json")
    assert created.status_code == 201, created.data
    leave_id = created.data["id"]
    assert created.data["status"] == "PENDING"
    assert Notification.objects.filter(user=hod.user, title="New leave request").exists()
    assert Notification.objects.filter(user=admin_user, title="New leave request").exists()

    res = as_user(hod.user).post(f"/api/leaves/{leave_id}/approve/", {"note": "Get well soon"}, format="json")
    assert res.status_code == 200 and res.data["status"] == "APPROVED"
    assert Notification.objects.filter(user=faculty.user, title="Leave approved").exists()
    # decisions are final
    assert as_user(hod.user).post(f"/api/leaves/{leave_id}/reject/", format="json").status_code == 400


def test_only_reviewers_in_scope_can_decide(as_user, faculty, faculty2, outsider_hod, student):
    leave_id = as_user(faculty.user).post("/api/leaves/", LEAVE, format="json").data["id"]
    assert as_user(faculty2.user).post(f"/api/leaves/{leave_id}/approve/").status_code == 403
    assert as_user(student.user).post(f"/api/leaves/{leave_id}/approve/").status_code == 403
    assert as_user(outsider_hod.user).post(f"/api/leaves/{leave_id}/approve/").status_code == 404  # other department: invisible


def test_hod_cannot_review_own_leave_but_admin_can(as_user, hod, admin_user):
    leave_id = as_user(hod.user).post("/api/leaves/", LEAVE, format="json").data["id"]
    assert as_user(hod.user).post(f"/api/leaves/{leave_id}/approve/").status_code == 403
    assert as_user(admin_user).post(f"/api/leaves/{leave_id}/approve/").status_code == 200


def test_overlapping_leave_rejected_and_withdraw_pending_only(as_user, faculty):
    client = as_user(faculty.user)
    first = client.post("/api/leaves/", LEAVE, format="json")
    assert client.post("/api/leaves/", {**LEAVE, "start_date": "2026-12-02", "end_date": "2026-12-05"}, format="json").status_code == 400
    assert client.post("/api/leaves/", {**LEAVE, "start_date": "2026-12-10", "end_date": "2026-12-09"}, format="json").status_code == 400
    assert client.delete(f"/api/leaves/{first.data['id']}/").status_code == 204
    assert LeaveRequest.objects.count() == 0


def test_faculty_see_only_their_own_leaves(as_user, faculty, faculty2):
    as_user(faculty.user).post("/api/leaves/", LEAVE, format="json")
    assert as_user(faculty2.user).get("/api/leaves/").data["count"] == 0
    assert as_user(faculty.user).get("/api/leaves/").data["count"] == 1


def test_notifications_are_private_and_markable(as_user, faculty, faculty2):
    Notification.objects.create(user=faculty.user, title="Hello")
    mine = as_user(faculty.user)
    assert mine.get("/api/notifications/unread_count/").data["count"] == 1
    assert as_user(faculty2.user).get("/api/notifications/").data["count"] == 0
    nid = mine.get("/api/notifications/").data["results"][0]["id"]
    assert as_user(faculty2.user).post(f"/api/notifications/{nid}/read/").status_code == 404
    assert mine.post(f"/api/notifications/{nid}/read/").data["is_read"] is True
    assert mine.get("/api/notifications/unread_count/").data["count"] == 0


@pytest.mark.parametrize("fixture_name,label", [
    ("admin_user", "Faculty"), ("hod", "Faculty in department"),
    ("faculty", "Upcoming lectures"), ("student", "Results published"),
])
def test_dashboard_is_role_aware(request, as_user, fixture_name, label):
    fixture = request.getfixturevalue(fixture_name)
    user = getattr(fixture, "user", fixture)
    res = as_user(user).get("/api/dashboard/")
    assert res.status_code == 200
    assert label in [s["label"] for s in res.data["stats"]]
