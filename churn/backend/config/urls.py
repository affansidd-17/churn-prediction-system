from django.urls import include, path
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.routers import SimpleRouter
from rest_framework.throttling import ScopedRateThrottle

from api import views


class Login(ObtainAuthToken):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"


router = SimpleRouter()
router.register("customers", views.CustomerViewSet)

urlpatterns = [path("api/", include([
    path("auth/login/", Login.as_view()),
    path("predict/", views.predict_one),
    path("predict/bulk/", views.predict_bulk),
    path("explain/<int:pk>/", views.explain),
    path("model/metrics/", views.metrics),
    path("dashboard/", views.dashboard),
    *router.urls,
]))]
