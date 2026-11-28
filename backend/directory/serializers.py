from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from accounts.models import Role

from .models import Department, FacultyProfile, StudentProfile

User = get_user_model()


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code"]


class UserBackedSerializer(serializers.ModelSerializer):
    """
    A profile (faculty/student) and its login account are created and edited together.
    Passwords are validated against Django's validators and stored hashed - never returned.
    """

    default_role = Role.STUDENT
    # Fields only an admin may change on an existing profile (a user editing themselves can't).
    admin_only_fields = ("department",)
    admin_only_user_fields = ("username", "password", "role")

    user_id = serializers.IntegerField(read_only=True)
    full_name = serializers.CharField(source="user.get_full_name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    username = serializers.CharField(source="user.username", max_length=150)
    email = serializers.EmailField(source="user.email")
    first_name = serializers.CharField(source="user.first_name", max_length=150)
    last_name = serializers.CharField(source="user.last_name", max_length=150, required=False, allow_blank=True)
    password = serializers.CharField(
        source="user.password", write_only=True, required=False, trim_whitespace=False,
        style={"input_type": "password"},
    )

    def validate(self, attrs):
        data = attrs.get("user", {})
        current = self.instance.user if self.instance else None
        others = User.objects.exclude(pk=current.pk) if current else User.objects.all()
        errors = {}
        if "username" in data and others.filter(username__iexact=data["username"]).exists():
            errors["username"] = "A user with that username already exists."
        if "email" in data and others.filter(email__iexact=data["email"]).exists():
            errors["email"] = "A user with that email already exists."
        password = data.get("password")
        if self.instance is None and not password:
            errors["password"] = "This field is required."
        if password:
            try:
                validate_password(password, user=current or User(username=data.get("username", "")))
            except DjangoValidationError as exc:
                errors["password"] = list(exc.messages)
        if errors:
            raise serializers.ValidationError(errors)
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        user_data = validated_data.pop("user")
        password = user_data.pop("password")
        role = user_data.pop("role", self.default_role)
        user = User(**user_data, role=role)
        user.set_password(password)
        user.save()
        return self.Meta.model.objects.create(user=user, **validated_data)

    @transaction.atomic
    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        request = self.context.get("request")
        is_admin = bool(request and request.user.role == Role.ADMIN)
        if not is_admin:
            for name in self.admin_only_fields:
                validated_data.pop(name, None)
            for name in self.admin_only_user_fields:
                user_data.pop(name, None)
        password = user_data.pop("password", None)
        user = instance.user
        for key, value in user_data.items():
            setattr(user, key, value)
        if password:
            user.set_password(password)
        user.save()
        return super().update(instance, validated_data)


class FacultyProfileSerializer(UserBackedSerializer):
    default_role = Role.FACULTY
    admin_only_fields = ("department", "designation")
    role = serializers.ChoiceField(
        source="user.role", choices=[Role.FACULTY, Role.HOD], required=False,
    )

    class Meta:
        model = FacultyProfile
        fields = [
            "id", "user_id", "full_name", "username", "email", "first_name", "last_name", "password", "role",
            "department", "department_name", "designation", "gender", "phone",
            "qualification", "experience_years", "teaching_subjects",
        ]


class StudentProfileSerializer(UserBackedSerializer):
    default_role = Role.STUDENT

    class Meta:
        model = StudentProfile
        fields = [
            "id", "user_id", "full_name", "username", "email", "first_name", "last_name", "password",
            "department", "department_name", "programme", "year", "gender", "phone",
        ]
