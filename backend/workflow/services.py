from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Notification

User = get_user_model()


def notify(users, title, message=""):
    """Create one in-app notification per user (duplicates removed)."""
    unique = {u.pk: u for u in users}.values()
    Notification.objects.bulk_create([Notification(user=u, title=title, message=message[:400]) for u in unique])


def notify_schedule_change(schedule, verb):
    """Tell the lecturer and the students of that department/year about a timetable change."""
    course = schedule.course
    when = timezone.localtime(schedule.start).strftime("%d %b %Y, %H:%M")
    students = User.objects.filter(
        student_profile__department_id=course.department_id, student_profile__year=course.year,
    )
    notify(
        [*students, schedule.faculty.user],
        f"Lecture {verb}",
        f"{course.code} {course.name} in {schedule.room} on {when}.",
    )
