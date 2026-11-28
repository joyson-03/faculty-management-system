from rest_framework import serializers

from accounts.models import Role
from directory.models import FacultyProfile, StudentProfile

from .models import (
    Course, CourseAllocation, Engagement, Feedback, Marksheet, Publication, Schedule,
)


def course_label(course):
    return f"{course.code} - {course.name}"


class CourseSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Course
        fields = ["id", "code", "name", "department", "department_name", "year"]

    def validate_department(self, department):
        user = self.context["request"].user
        if user.role == Role.HOD and department.id != user.department_id:
            raise serializers.ValidationError("You can only manage courses in your own department.")
        return department


class CourseAllocationSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.user.get_full_name", read_only=True)
    course_label = serializers.SerializerMethodField()

    class Meta:
        model = CourseAllocation
        fields = ["id", "faculty", "faculty_name", "course", "course_label", "academic_term"]

    def get_course_label(self, obj):
        return course_label(obj.course)

    def validate(self, attrs):
        faculty = attrs.get("faculty") or self.instance.faculty
        course = attrs.get("course") or self.instance.course
        user = self.context["request"].user
        if faculty.department_id != course.department_id:
            raise serializers.ValidationError("Faculty and course must belong to the same department.")
        if user.role == Role.HOD and course.department_id != user.department_id:
            raise serializers.ValidationError("You can only allocate courses in your own department.")
        return attrs


class FacultyOwnedSerializer(serializers.ModelSerializer):
    """
    Records owned by a faculty member. Faculty always write for themselves (the client cannot
    spoof another owner); HODs may write for faculty in their department; admins for anyone.
    """

    faculty = serializers.PrimaryKeyRelatedField(
        queryset=FacultyProfile.objects.select_related("department"), required=False,
    )
    faculty_name = serializers.CharField(source="faculty.user.get_full_name", read_only=True)

    def _resolve_faculty(self, attrs):
        user = self.context["request"].user
        if user.role == Role.FACULTY:
            if user.faculty is None:
                raise serializers.ValidationError("Your account has no faculty profile.")
            return user.faculty
        faculty = attrs.get("faculty") or (self.instance.faculty if self.instance else None)
        if faculty is None and user.role == Role.HOD:
            faculty = user.faculty
        if faculty is None:
            raise serializers.ValidationError({"faculty": "This field is required."})
        if user.role == Role.HOD and faculty.department_id != user.department_id:
            raise serializers.ValidationError({"faculty": "You can only manage faculty in your own department."})
        return faculty

    def validate(self, attrs):
        attrs = super().validate(attrs)
        attrs["faculty"] = self._resolve_faculty(attrs)
        return attrs


class ScheduleSerializer(FacultyOwnedSerializer):
    course_label = serializers.SerializerMethodField()

    class Meta:
        model = Schedule
        fields = ["id", "faculty", "faculty_name", "course", "course_label", "room", "topic", "start", "end"]

    def get_course_label(self, obj):
        return course_label(obj.course)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        start = attrs.get("start") or self.instance.start
        end = attrs.get("end") or self.instance.end
        room = attrs.get("room") or self.instance.room
        if end <= start:
            raise serializers.ValidationError({"end": "End time must be after the start time."})
        overlapping = Schedule.objects.filter(start__lt=end, end__gt=start)
        if self.instance:
            overlapping = overlapping.exclude(pk=self.instance.pk)
        if overlapping.filter(faculty=attrs["faculty"]).exists():
            raise serializers.ValidationError({"start": "This faculty member already has a lecture in that time slot."})
        if overlapping.filter(room__iexact=room).exists():
            raise serializers.ValidationError({"room": "That room is already booked in that time slot."})
        return attrs


class PublicationSerializer(FacultyOwnedSerializer):
    has_file = serializers.SerializerMethodField()

    class Meta:
        model = Publication
        fields = [
            "id", "faculty", "faculty_name", "title", "authors", "journal_name", "issue_no", "total_pages",
            "publisher_name", "publish_date", "indexing", "doi", "url", "file", "has_file",
            "original_filename", "uploaded_at",
        ]
        read_only_fields = ["original_filename", "uploaded_at"]
        extra_kwargs = {"file": {"write_only": True, "required": False}}

    def get_has_file(self, obj):
        return bool(obj.file)


class EngagementSerializer(FacultyOwnedSerializer):
    class Meta:
        model = Engagement
        fields = [
            "id", "faculty", "faculty_name", "description", "from_date", "to_date",
            "venue", "place", "state", "engagement_type",
        ]

    def validate(self, attrs):
        attrs = super().validate(attrs)
        from_date = attrs.get("from_date") or self.instance.from_date
        to_date = attrs.get("to_date") or self.instance.to_date
        if to_date < from_date:
            raise serializers.ValidationError({"to_date": "End date cannot be before the start date."})
        return attrs


class MarksheetSerializer(FacultyOwnedSerializer):
    course_label = serializers.SerializerMethodField()
    has_file = serializers.SerializerMethodField()

    class Meta:
        model = Marksheet
        fields = [
            "id", "faculty", "faculty_name", "course", "course_label", "description",
            "file", "has_file", "original_filename", "uploaded_at",
        ]
        read_only_fields = ["original_filename", "uploaded_at"]
        extra_kwargs = {"file": {"write_only": True}}

    def get_course_label(self, obj):
        return course_label(obj.course)

    def get_has_file(self, obj):
        return bool(obj.file)


class FeedbackSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.user.get_full_name", read_only=True)
    course_label = serializers.SerializerMethodField()

    class Meta:
        model = Feedback
        fields = ["id", "faculty", "faculty_name", "course", "course_label", "rating", "comment", "created_at"]
        read_only_fields = ["created_at"]

    def get_course_label(self, obj):
        return course_label(obj.course)

    def validate(self, attrs):
        student = self.context["request"].user.student
        if student is None:
            raise serializers.ValidationError("Your account has no student profile.")
        if Feedback.objects.filter(student=student, faculty=attrs["faculty"], course=attrs["course"]).exists():
            raise serializers.ValidationError("You have already submitted feedback for this faculty and course.")
        return attrs
