from django.contrib import admin

from .models import Project


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "status", "tenant")

    def get_queryset(self, request):
        # Admin is staff-only; bypass the tenant-scoped manager deliberately.
        return Project.all_objects.all()
