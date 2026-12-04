from django.db import models


class Role(models.TextChoices):
    ADMIN = "admin", "Admin"
    HR = "hr", "HR"
    MANAGER = "manager", "Manager"
    EMPLOYEE = "employee", "Employee"


# Roles that can do everything inside a tenant.
HR_ROLES = frozenset({Role.ADMIN, Role.HR})
