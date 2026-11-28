from pathlib import Path

from django.db.models import Avg, Count
from django.http import FileResponse, Http404
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.models import Role
from accounts.permissions import IsOwnerOrManager, RoleBasedPermission, has_role
from accounts.scoping import student_scope
from workflow.services import notify_schedule_change

from .models import Course, CourseAllocation, Engagement, Feedback, Marksheet, Publication, Schedule
from .serializers import (
    CourseAllocationSerializer, CourseSerializer, EngagementSerializer, FeedbackSerializer,
    MarksheetSerializer, PublicationSerializer, ScheduleSerializer,
)

FACULTY_WRITERS = (Role.ADMIN, Role.HOD, Role.FACULTY)


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.select_related("department")
    serializer_class = CourseSerializer
    permission_classes = [RoleBasedPermission]
    write_roles = (Role.ADMIN, Role.HOD)
    filterset_fields = ["department", "year"]
    search_fields = ["code", "name"]
    ordering_fields = ["code", "name", "year"]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == Role.STUDENT:
            return student_scope(qs, self.request.user, "department_id", "year")
        return qs


class CourseAllocationViewSet(viewsets.ModelViewSet):
    queryset = CourseAllocation.objects.select_related("faculty__user", "course")
    serializer_class = CourseAllocationSerializer
    permission_classes = [RoleBasedPermission]
    read_roles = (Role.ADMIN, Role.HOD, Role.FACULTY)
    write_roles = (Role.ADMIN, Role.HOD)
    filterset_fields = ["faculty", "course", "academic_term"]
    search_fields = ["academic_term", "course__code", "course__name", "faculty__user__first_name"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == Role.FACULTY:
            return qs.filter(faculty__user=user)
        if user.role == Role.HOD:
            return qs.filter(course__department_id=user.department_id)
        return qs


class FacultyOwnedViewSet(viewsets.ModelViewSet):
    """Shared behaviour for records that belong to a faculty member."""

    permission_classes = [RoleBasedPermission, IsOwnerOrManager]
    write_roles = FACULTY_WRITERS
    filterset_fields = ["faculty"]


class ScheduleViewSet(FacultyOwnedViewSet):
    queryset = Schedule.objects.select_related("faculty__user", "course")
    serializer_class = ScheduleSerializer
    filterset_fields = ["faculty", "course", "course__department", "course__year"]
    search_fields = ["topic", "room", "course__name", "course__code", "faculty__user__first_name", "faculty__user__last_name"]
    ordering_fields = ["start"]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == Role.STUDENT:
            return student_scope(qs, self.request.user, "course__department_id", "course__year")
        return qs

    def perform_create(self, serializer):
        notify_schedule_change(serializer.save(), "scheduled")

    def perform_update(self, serializer):
        notify_schedule_change(serializer.save(), "updated")


class FileDownloadMixin:
    """Authorised file download: access is decided by get_object(), never by a user-supplied path."""

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        obj = self.get_object()
        if not obj.file:
            raise Http404("No file attached.")
        return FileResponse(
            obj.file.open("rb"), as_attachment=True,
            filename=obj.original_filename or Path(obj.file.name).name,
        )


class PublicationViewSet(FileDownloadMixin, FacultyOwnedViewSet):
    queryset = Publication.objects.select_related("faculty__user")
    serializer_class = PublicationSerializer
    filterset_fields = ["faculty", "indexing", "faculty__department"]
    search_fields = ["title", "authors", "journal_name", "doi", "faculty__user__first_name", "faculty__user__last_name"]
    ordering_fields = ["publish_date", "uploaded_at"]


class EngagementViewSet(FacultyOwnedViewSet):
    queryset = Engagement.objects.select_related("faculty__user")
    serializer_class = EngagementSerializer
    filterset_fields = ["faculty", "engagement_type", "faculty__department"]
    search_fields = ["description", "venue", "place", "state", "faculty__user__first_name", "faculty__user__last_name"]
    ordering_fields = ["from_date"]


class MarksheetViewSet(FileDownloadMixin, FacultyOwnedViewSet):
    queryset = Marksheet.objects.select_related("faculty__user", "course")
    serializer_class = MarksheetSerializer
    filterset_fields = ["faculty", "course", "course__year"]
    search_fields = ["description", "course__code", "course__name", "faculty__user__first_name"]
    ordering_fields = ["uploaded_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.user.role == Role.STUDENT:  # students only see results for their own department/year
            return student_scope(qs, self.request.user, "course__department_id", "course__year")
        return qs


class FeedbackViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    queryset = Feedback.objects.select_related("faculty__user", "course", "student")
    serializer_class = FeedbackSerializer
    permission_classes = [RoleBasedPermission]
    write_roles = (Role.STUDENT,)
    filterset_fields = ["faculty", "course", "rating"]
    search_fields = ["comment", "faculty__user__first_name", "course__name"]
    ordering_fields = ["created_at", "rating"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == Role.STUDENT:
            return qs.filter(student__user=user)
        if user.role == Role.FACULTY:
            return qs.filter(faculty__user=user)
        if user.role == Role.HOD:
            return qs.filter(faculty__department_id=user.department_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(student=self.request.user.student)

    @action(detail=False, methods=["get"], permission_classes=[has_role(Role.ADMIN, Role.HOD)])
    def summary(self, request):
        """Average rating and response count per faculty member."""
        rows = (
            self.filter_queryset(self.get_queryset())
            .order_by()
            .values("faculty", "faculty__user__first_name", "faculty__user__last_name")
            .annotate(average_rating=Avg("rating"), responses=Count("id"))
            .order_by("-average_rating")
        )
        return Response([
            {
                "faculty": r["faculty"],
                "faculty_name": f'{r["faculty__user__first_name"]} {r["faculty__user__last_name"]}'.strip(),
                "average_rating": round(r["average_rating"], 2),
                "responses": r["responses"],
            }
            for r in rows
        ])
