import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models

from directory.models import Department, FacultyProfile, StudentProfile


def upload_to(instance, filename):
    """Never trust the client's filename on disk: store under a random name, keep the extension."""
    return f"{instance._meta.model_name}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def validate_file_size(file):
    limit = settings.MAX_UPLOAD_MB * 1024 * 1024
    if file.size > limit:
        raise ValidationError(f"File too large (max {settings.MAX_UPLOAD_MB} MB).")


class StoredFileMixin(models.Model):
    original_filename = models.CharField(max_length=255, blank=True)

    class Meta:
        abstract = True

    def remember_filename(self):
        if self.file and not self.file._committed:
            self.original_filename = Path(self.file.name).name[:255]

    def save(self, *args, **kwargs):
        self.remember_filename()
        super().save(*args, **kwargs)


class Course(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="courses")
    year = models.PositiveSmallIntegerField(default=1, validators=[MinValueValidator(1), MaxValueValidator(6)])

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class CourseAllocation(models.Model):
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name="allocations")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="allocations")
    academic_term = models.CharField(max_length=40, help_text="e.g. 2026-27 Semester 1")

    class Meta:
        ordering = ["-academic_term", "course__code"]
        constraints = [
            models.UniqueConstraint(fields=["faculty", "course", "academic_term"], name="unique_allocation"),
        ]


class Schedule(models.Model):
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name="schedules")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="schedules")
    room = models.CharField(max_length=40)
    topic = models.CharField(max_length=200, blank=True)
    start = models.DateTimeField()
    end = models.DateTimeField()

    class Meta:
        ordering = ["start"]
        indexes = [models.Index(fields=["start", "end"])]


class Indexing(models.TextChoices):
    SCOPUS = "SCOPUS", "Scopus"
    SCI = "SCI", "SCI / SCIE"
    WOS = "WOS", "Web of Science"
    UGC = "UGC", "UGC CARE"
    OTHER = "OTHER", "Other"


class Publication(StoredFileMixin):
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name="publications")
    title = models.CharField(max_length=300)
    authors = models.CharField(max_length=300)
    journal_name = models.CharField(max_length=200)
    issue_no = models.CharField(max_length=40, blank=True)
    total_pages = models.PositiveIntegerField(null=True, blank=True)
    publisher_name = models.CharField(max_length=200, blank=True)
    publish_date = models.DateField()
    indexing = models.CharField(max_length=10, choices=Indexing.choices, default=Indexing.OTHER)
    doi = models.CharField(max_length=120, blank=True)
    url = models.URLField(blank=True)
    file = models.FileField(
        upload_to=upload_to, blank=True,
        validators=[FileExtensionValidator(["pdf", "doc", "docx"]), validate_file_size],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-publish_date"]


class EngagementType(models.TextChoices):
    INVIGILATION = "INVIGILATION", "Invigilation"
    EVALUATION = "EVALUATION", "Paper evaluation"
    CONFERENCE = "CONFERENCE", "Conference"
    WORKSHOP = "WORKSHOP", "Workshop / FDP"
    GUEST_LECTURE = "GUEST_LECTURE", "Guest lecture"
    OTHER = "OTHER", "Other"


class Engagement(models.Model):
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name="engagements")
    description = models.CharField(max_length=250)
    from_date = models.DateField()
    to_date = models.DateField()
    venue = models.CharField(max_length=150, blank=True)
    place = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    engagement_type = models.CharField(max_length=20, choices=EngagementType.choices, default=EngagementType.OTHER)

    class Meta:
        ordering = ["-from_date"]


class Marksheet(StoredFileMixin):
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name="marksheets")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="marksheets")
    description = models.CharField(max_length=250, blank=True)
    file = models.FileField(
        upload_to=upload_to,
        validators=[FileExtensionValidator(["pdf", "csv", "xls", "xlsx", "doc", "docx"]), validate_file_size],
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]


class Feedback(models.Model):
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="feedback")
    faculty = models.ForeignKey(FacultyProfile, on_delete=models.CASCADE, related_name="feedback")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="feedback")
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(fields=["student", "faculty", "course"], name="one_feedback_per_course"),
        ]
