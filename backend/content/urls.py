from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AlbumViewSet,
    ArticleViewSet,
    BlessingViewSet,
    PhotoViewSet,
    SiteOverviewView,
)

router = DefaultRouter()
router.register("articles", ArticleViewSet, basename="article")
router.register("albums", AlbumViewSet, basename="album")
router.register("photos", PhotoViewSet, basename="photo")
router.register("blessings", BlessingViewSet, basename="blessing")

urlpatterns = [
    path("overview/", SiteOverviewView.as_view(), name="site-overview"),
    path("", include(router.urls)),
]