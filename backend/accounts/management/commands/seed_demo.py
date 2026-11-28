import secrets
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from academics.models import Course, CourseAllocation, Engagement, Publication, Schedule
from accounts.models import Role
from directory.models import Department, FacultyProfile, StudentProfile
from workflow.services import notify

User = get_user_model()


class Command(BaseCommand):
    help = "Create demo departments, users and sample records (for local demos only)."

    def add_arguments(self, parser):
        parser.add_argument("--password", help="Password for every demo account (random if omitted).")
        parser.add_argument("--force", action="store_true", help="Allow running with DJANGO_DEBUG off.")

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts["force"]:
            raise CommandError("Refusing to seed demo data with DEBUG off. Pass --force if you really mean it.")
        if User.objects.filter(username="admin").exists():
            raise CommandError("Demo data already exists (user 'admin' found).")
        password = opts["password"] or secrets.token_urlsafe(12)

        cse = Department.objects.create(name="Computer Science", code="CSE")
        ece = Department.objects.create(name="Electronics", code="ECE")

        def make_user(username, first, last, role, **extra):
            user = User(username=username, first_name=first, last_name=last, email=f"{username}@example.edu", role=role, **extra)
            user.set_password(password)
            user.save()
            return user

        make_user("admin", "Site", "Admin", Role.ADMIN, is_staff=True, is_superuser=True)
        hod = FacultyProfile.objects.create(
            user=make_user("hod.cse", "Meera", "Rao", Role.HOD), department=cse,
            designation="Professor & HOD", qualification="Ph.D", experience_years=18, teaching_subjects="Algorithms")
        suresh = FacultyProfile.objects.create(
            user=make_user("suresh", "Suresh", "Kumar", Role.FACULTY), department=cse,
            designation="Assistant Professor", qualification="M.Tech", experience_years=10, teaching_subjects="Java, OOP")
        john = FacultyProfile.objects.create(
            user=make_user("john", "John", "Mathew", Role.FACULTY), department=cse,
            designation="Assistant Professor", qualification="M.Sc", experience_years=3, teaching_subjects="C++")
        FacultyProfile.objects.create(
            user=make_user("anita", "Anita", "Desai", Role.FACULTY), department=ece,
            designation="Associate Professor", qualification="Ph.D", experience_years=12, teaching_subjects="Signals")
        students = [
            StudentProfile.objects.create(user=make_user(name, name.title(), "", Role.STUDENT),
                                          department=cse, programme="B.Tech", year=1)
            for name in ("alice", "kumar")
        ]

        java = Course.objects.create(code="CS102", name="Object Oriented Programming", department=cse, year=1)
        cpp = Course.objects.create(code="CS101", name="Programming in C++", department=cse, year=1)
        CourseAllocation.objects.create(faculty=suresh, course=java, academic_term="2026-27 Semester 1")
        CourseAllocation.objects.create(faculty=john, course=cpp, academic_term="2026-27 Semester 1")

        start = timezone.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
        Schedule.objects.create(faculty=suresh, course=java, room="B-3", topic="Inheritance", start=start, end=start + timedelta(hours=1))
        Schedule.objects.create(faculty=john, course=cpp, room="B-5", topic="Pointers", start=start + timedelta(hours=2), end=start + timedelta(hours=3))
        Publication.objects.create(
            faculty=john, title="Cyber Attack Detection from IoT Devices", authors="John, Chu Yan",
            journal_name="IEEE Access", publisher_name="IEEE", publish_date=date(2024, 2, 7), indexing="SCOPUS")
        Engagement.objects.create(
            faculty=suresh, description="Invigilation duty", from_date=date(2026, 12, 14), to_date=date(2026, 12, 21),
            venue="JBIT College", place="Hyderabad", state="Telangana", engagement_type="INVIGILATION")
        notify([s.user for s in students], "Welcome", "Your timetable is available under Schedules.")

        self.stdout.write(self.style.SUCCESS("Demo data created."))
        self.stdout.write(f"Accounts: admin, hod.cse, suresh, john, anita, alice, kumar   Password: {password}")
        _ = (ece, hod)
