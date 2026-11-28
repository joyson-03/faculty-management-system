from django.contrib import admin

from .models import LeaveRequest, Notification

admin.site.register(LeaveRequest)
admin.site.register(Notification)
