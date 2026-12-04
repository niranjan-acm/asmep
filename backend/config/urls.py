from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


def health(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", health),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/v1/auth/token/", TokenObtainPairView.as_view()),
    path("api/v1/auth/token/refresh/", TokenRefreshView.as_view()),
    path("api/v1/pmg/", include("modules.pmg.api.v1.urls")),
    path("api/v1/disciplines/", include("modules.disciplines.api.v1.urls")),
    path("api/v1/hrms/", include("modules.hrms.api.v1.urls")),
    path("api/v1/procurement/", include("modules.procurement.api.v1.urls")),
    # <new-module-urls>
]
