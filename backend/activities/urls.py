from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ActivityViewSet,
    RegistrationViewSet,
    RouteViewSet,
    TrainingLogViewSet,
)

router = DefaultRouter()
router.register("routes", RouteViewSet, basename="route")
router.register("activities", ActivityViewSet, basename="activity")
router.register("registrations", RegistrationViewSet, basename="registration")
router.register("training-logs", TrainingLogViewSet, basename="training-log")

urlpatterns = [path("", include(router.urls))]