from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.utils import OpenApiExample, extend_schema, extend_schema_view
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


@extend_schema_view(
    post=extend_schema(
        tags=["Authentication"],
        summary="Sign in and get access and refresh tokens",
        description=(
            "Replace the example fields with your login details. Copy the access value into "
            "Authorize under jwtAuth without the Bearer prefix. Call GET /api/v1/hrms/me/ "
            "to check your role and permissions. Keep both tokens private."
        ),
        examples=[
            OpenApiExample("Sign in", value={"username": "<username>", "password": "<password>"}, request_only=True)
        ],
    )
)
class LoginView(TokenObtainPairView):
    pass


@extend_schema_view(
    post=extend_schema(
        tags=["Authentication"],
        summary="Refresh an access token",
        description="Send your refresh token. Replace the access token in Authorize with the returned access value.",
        examples=[OpenApiExample("Refresh", value={"refresh": "<refresh token>"}, request_only=True)],
    )
)
class RefreshView(TokenRefreshView):
    pass


def health(_request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("health/", health),
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/v1/auth/token/", LoginView.as_view()),
    path("api/v1/auth/token/refresh/", RefreshView.as_view()),
    path("api/v1/pmg/", include("modules.pmg.api.v1.urls")),
    path("api/v1/disciplines/", include("modules.disciplines.api.v1.urls")),
    path("api/v1/hrms/", include("modules.hrms.api.v1.urls")),
    path("api/v1/procurement/", include("modules.procurement.api.v1.urls")),
    # <new-module-urls>
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
