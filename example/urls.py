"""URLs of the example project."""

from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from shop import views

router = DefaultRouter()
router.register("products", views.ProductViewSet)

urlpatterns = [
    path("api/", include(router.urls)),
    path("api/crash/", views.CrashView.as_view()),
    path("health/", views.health),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema")),
]

handler404 = "drf_standardized_responses.views.page_not_found"
handler500 = "drf_standardized_responses.views.server_error"
