from django.db import models


class Role(models.TextChoices):
    ADMIN = "admin", "Admin"
    HR = "hr", "HR"
    JUNIOR_HR = "junior_hr", "Junior HR"
    DEPARTMENT_HEAD = "department_head", "Department Head"
    CEO = "ceo", "CEO"
    DIRECTOR = "director", "Director"
    MANAGER = "manager", "Manager"
    EMPLOYEE = "employee", "Employee"


# Roles that can do everything inside a tenant.
HR_ROLES = frozenset({Role.ADMIN, Role.HR})
