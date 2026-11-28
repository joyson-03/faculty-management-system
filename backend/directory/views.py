from django.db import transaction
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from accounts.models import Role
from accounts.permissions import IsSelfOrAdmin, RoleBasedPermission, has_role

from .models import Department, FacultyProfile, StudentProfile
from .serializers import DepartmentSerializer, FacultyProfileSerializer, StudentProfileSerializer


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [RoleBasedPermission]
    write_roles = (Role.ADMIN,)
    search_fields = ["name", "code"]
    ordering_fields = ["name", "code"]


class FacultyProfileViewSet(viewsets.ModelViewSet):
    queryset = FacultyProfile.objects.select_related("user", "department")
    serializer_class = FacultyProfileSerializer
    filterset_fields = ["department", "gender", "user__role"]
    search_fields = [
        "user__first_name", "user__last_name", "user__username", "user__email",
        "qualification", "teaching_subjects", "designation",
    ]
    ordering_fields = ["user__first_name", "experience_years", "department__name"]

    def get_permissions(self):
        if self.action in ("create", "destroy"):
            return [has_role(Role.ADMIN)()]
        if self.action in ("update", "partial_update"):
            return [has_role(Role.ADMIN, Role.HOD, Role.FACULTY)(), IsSelfOrAdmin()]
        return [IsAuthenticated()]

    @transaction.atomic
    def perform_destroy(self, instance):
        user = instance.user
        instance.delete()
        user.delete()


class StudentProfileViewSet(viewsets.ModelViewSet):
    queryset = StudentProfile.objects.select_related("user", "department")
    serializer_class = StudentProfileSerializer
    permission_classes = [RoleBasedPermission]
    read_roles = None  # students may only see themselves (see get_queryset)
    write_roles = (Role.ADMIN,)
    filterset_fields = ["department", "year", "programme"]
    search_fields = ["user__first_name", "user__last_name", "user__username", "user__email", "programme"]
    ordering_fields = ["user__first_name", "year"]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if user.role == Role.STUDENT:
            return qs.filter(user=user)
        if user.role == Role.HOD:
            return qs.filter(department_id=user.department_id)
        return qs

    @transaction.atomic
    def perform_destroy(self, instance):
        user = instance.user
        instance.delete()
        user.delete()
