from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from academics.views import (
    CourseAllocationViewSet,
    CourseViewSet,
    EngagementViewSet,
    FeedbackViewSet,
    MarksheetViewSet,
    PublicationViewSet,
    ScheduleViewSet,
)
from directory.views import DepartmentViewSet, FacultyProfileViewSet, StudentProfileViewSet
from workflow.views import DashboardView, LeaveRequestViewSet, NotificationViewSet

router = DefaultRouter()
router.register("departments", DepartmentViewSet, basename="department")
router.register("faculty", FacultyProfileViewSet, basename="faculty")
router.register("students", StudentProfileViewSet, basename="student")
router.register("courses", CourseViewSet, basename="course")
router.register("allocations", CourseAllocationViewSet, basename="allocation")
router.register("schedules", ScheduleViewSet, basename="schedule")
router.register("publications", PublicationViewSet, basename="publication")
router.register("engagements", EngagementViewSet, basename="engagement")
router.register("marksheets", MarksheetViewSet, basename="marksheet")
router.register("feedback", FeedbackViewSet, basename="feedback")
router.register("leaves", LeaveRequestViewSet, basename="leave")
router.register("notifications", NotificationViewSet, basename="notification")


def health(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/auth/", include("accounts.urls")),
    path("api/dashboard/", DashboardView.as_view(), name="dashboard"),
    path("api/", include(router.urls)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]
