from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import GearLoanViewSet, GearViewSet

router = DefaultRouter()
router.register("gears", GearViewSet, basename="gear")
router.register("gear-loans", GearLoanViewSet, basename="gear-loan")

urlpatterns = [path("", include(router.urls))]