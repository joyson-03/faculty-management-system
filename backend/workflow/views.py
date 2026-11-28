from django.contrib.auth import get_user_model
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from academics.models import Course, Engagement, Marksheet, Publication, Schedule
from accounts.models import Role
from accounts.permissions import has_role
from accounts.scoping import student_scope
from directory.models import Department, FacultyProfile, StudentProfile

from .models import LeaveRequest, LeaveStatus, Notification
from .serializers import LeaveDecisionSerializer, LeaveRequestSerializer, NotificationSerializer
from .services import notify

User = get_user_model()


class LeaveRequestViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin, viewsets.GenericViewSet,
):
    queryset = LeaveRequest.objects.select_related("faculty__user", "faculty__department", "reviewed_by")
    serializer_class = LeaveRequestSerializer
    filterset_fields = ["status", "leave_type", "faculty"]
    search_fields = ["reason", "faculty__user__first_name", "faculty__user__last_name"]
    ordering_fields = ["created_at", "start_date"]

    def get_permissions(self):
        if self.action in ("create", "destroy"):
            return [has_role(Role.FACULTY, Role.HOD)()]
        if self.action in ("approve", "reject"):
            return [has_role(Role.ADMIN, Role.HOD)()]
        return [has_role(Role.ADMIN, Role.HOD, Role.FACULTY)()]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == Role.FACULTY:
            return qs.filter(faculty__user=user)
        if user.role == Role.HOD:
            return qs.filter(faculty__department_id=user.department_id)
        return qs

    def perform_create(self, serializer):
        leave = serializer.save(faculty=self.request.user.faculty)
        reviewers = User.objects.filter(role=Role.ADMIN) | User.objects.filter(
            role=Role.HOD, faculty_profile__department_id=leave.faculty.department_id,
        )
        notify(
            reviewers.exclude(pk=self.request.user.pk),
            "New leave request",
            f"{leave.faculty} requested {leave.get_leave_type_display().lower()} leave "
            f"from {leave.start_date:%d %b} to {leave.end_date:%d %b}.",
        )

    def perform_destroy(self, instance):
        if instance.faculty.user_id != self.request.user.id:
            raise PermissionDenied("You can only withdraw your own leave requests.")
        if instance.status != LeaveStatus.PENDING:
            raise ValidationError("Only pending requests can be withdrawn.")
        instance.delete()

    def _decide(self, request, new_status):
        leave = self.get_object()
        if leave.faculty.user_id == request.user.id:
            raise PermissionDenied("You cannot review your own leave request.")
        if leave.status != LeaveStatus.PENDING:
            raise ValidationError("Only pending requests can be reviewed.")
        data = LeaveDecisionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        leave.status = new_status
        leave.reviewed_by = request.user
        leave.reviewed_at = timezone.now()
        leave.review_note = data.validated_data.get("note", "")
        leave.save()
        notify(
            [leave.faculty.user],
            f"Leave {leave.get_status_display().lower()}",
            f"Your leave from {leave.start_date:%d %b} to {leave.end_date:%d %b} was "
            f"{leave.get_status_display().lower()}. {leave.review_note}".strip(),
        )
        return Response(self.get_serializer(leave).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        return self._decide(request, LeaveStatus.APPROVED)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        return self._decide(request, LeaveStatus.REJECTED)


class NotificationViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    serializer_class = NotificationSerializer
    queryset = Notification.objects.all()
    filterset_fields = ["is_read"]

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        return Response({"count": self.get_queryset().filter(is_read=False).count()})

    @action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save(update_fields=["is_read"])
        return Response(self.get_serializer(notification).data)

    @action(detail=False, methods=["post"])
    def read_all(self, request):
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DashboardView(APIView):
    """Role-aware summary: a few headline numbers plus the next lectures."""

    @extend_schema(responses=OpenApiTypes.OBJECT)
    def get(self, request):
        user = request.user
        now = timezone.now()
        lectures = Schedule.objects.filter(end__gte=now).select_related("faculty__user", "course")
        unread = Notification.objects.filter(user=user, is_read=False).count()
        dept = user.department_id

        if user.role == Role.ADMIN:
            stats = [
                ("Faculty", FacultyProfile.objects.count()),
                ("Students", StudentProfile.objects.count()),
                ("Departments", Department.objects.count()),
                ("Courses", Course.objects.count()),
                ("Leave requests awaiting review", LeaveRequest.objects.filter(status=LeaveStatus.PENDING).count()),
                ("Publications", Publication.objects.count()),
            ]
        elif user.role == Role.HOD:
            lectures = lectures.filter(course__department_id=dept)
            stats = [
                ("Faculty in department", FacultyProfile.objects.filter(department_id=dept).count()),
                ("Students in department", StudentProfile.objects.filter(department_id=dept).count()),
                ("Courses", Course.objects.filter(department_id=dept).count()),
                ("Leave requests awaiting review", LeaveRequest.objects.filter(
                    status=LeaveStatus.PENDING, faculty__department_id=dept).exclude(faculty__user=user).count()),
            ]
        elif user.role == Role.FACULTY:
            lectures = lectures.filter(faculty__user=user)
            stats = [
                ("Upcoming lectures", lectures.count()),
                ("Leave requests pending", LeaveRequest.objects.filter(
                    faculty__user=user, status=LeaveStatus.PENDING).count()),
                ("Publications", Publication.objects.filter(faculty__user=user).count()),
                ("Engagements", Engagement.objects.filter(faculty__user=user).count()),
            ]
        else:
            lectures = student_scope(lectures, user, "course__department_id", "course__year")
            marksheets = student_scope(Marksheet.objects.all(), user, "course__department_id", "course__year")
            stats = [("Upcoming lectures", lectures.count()), ("Results published", marksheets.count())]

        stats.append(("Unread notifications", unread))
        upcoming = [
            {
                "id": s.id, "course": f"{s.course.code} {s.course.name}", "faculty": s.faculty.user.get_full_name(),
                "room": s.room, "topic": s.topic, "start": s.start, "end": s.end,
            }
            for s in lectures.order_by("start")[:6]
        ]
        return Response({
            "role": user.role,
            "stats": [{"label": label, "value": value} for label, value in stats],
            "upcoming": upcoming,
        })
