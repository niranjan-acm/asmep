from django.urls import path
from rest_framework.routers import SimpleRouter

from .views import ProjectListCreateView, ProjectMasterViewSet

urlpatterns = [path("projects/", ProjectListCreateView.as_view(), name="pmg-projects")]

router = SimpleRouter()
router.register("project-masters", ProjectMasterViewSet, basename="project-master")
urlpatterns += router.urls
