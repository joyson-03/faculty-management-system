from django.contrib import admin

from .models import Course, CourseAllocation, Engagement, Feedback, Marksheet, Publication, Schedule

for model in (Course, CourseAllocation, Schedule, Publication, Engagement, Marksheet, Feedback):
    admin.site.register(model)
