from rest_framework import serializers

from .models import LeaveRequest, LeaveStatus, Notification


class LeaveRequestSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.user.get_full_name", read_only=True)
    department_name = serializers.CharField(source="faculty.department.name", read_only=True)
    reviewed_by_name = serializers.CharField(source="reviewed_by.get_full_name", read_only=True, allow_null=True)

    class Meta:
        model = LeaveRequest
        fields = [
            "id", "faculty", "faculty_name", "department_name", "leave_type", "start_date", "end_date",
            "reason", "status", "reviewed_by_name", "review_note", "reviewed_at", "created_at",
        ]
        read_only_fields = ["faculty", "status", "review_note", "reviewed_at", "created_at"]

    def validate(self, attrs):
        if attrs["end_date"] < attrs["start_date"]:
            raise serializers.ValidationError({"end_date": "End date cannot be before the start date."})
        faculty = self.context["request"].user.faculty
        if faculty is None:
            raise serializers.ValidationError("Your account has no faculty profile.")
        clash = LeaveRequest.objects.filter(
            faculty=faculty, start_date__lte=attrs["end_date"], end_date__gte=attrs["start_date"],
        ).exclude(status=LeaveStatus.REJECTED)
        if clash.exists():
            raise serializers.ValidationError("You already have a leave request covering these dates.")
        return attrs


class LeaveDecisionSerializer(serializers.Serializer):
    note = serializers.CharField(required=False, allow_blank=True, max_length=300)


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "is_read", "created_at"]
        read_only_fields = fields
