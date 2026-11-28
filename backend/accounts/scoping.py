def student_scope(queryset, user, dept_lookup, year_lookup):
    """Limit a queryset to what a student may see: their own department and year."""
    profile = user.student
    if profile is None:
        return queryset.none()
    return queryset.filter(**{dept_lookup: profile.department_id, year_lookup: profile.year})
