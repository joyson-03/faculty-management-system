from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Admin"
    HOD = "HOD", "Head of department"
    FACULTY = "FACULTY", "Faculty"
    STUDENT = "STUDENT", "Student"


class User(AbstractUser):
    email = models.EmailField("email address", unique=True)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.STUDENT)

    REQUIRED_FIELDS = ["email"]

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = Role.ADMIN
        super().save(*args, **kwargs)

    @property
    def faculty(self):
        """FacultyProfile for faculty/HOD users, else None."""
        return getattr(self, "faculty_profile", None)

    @property
    def student(self):
        return getattr(self, "student_profile", None)

    @property
    def department_id(self):
        profile = self.faculty or self.student
        return profile.department_id if profile else None
