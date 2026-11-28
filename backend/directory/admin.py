from django.contrib import admin

from .models import Department, FacultyProfile, StudentProfile

admin.site.register(Department)
admin.site.register(FacultyProfile)
admin.site.register(StudentProfile)
