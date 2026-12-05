from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

from .upload_views import ImageUploadView

urlpatterns = [
    path("api/auth/", include("accounts.urls_auth")),
    path("api/upload/", ImageUploadView.as_view(), name="image-upload"),
    path("api/", include("accounts.urls")),
    path("api/", include("activities.urls")),
    path("api/", include("gear.urls")),
    path("api/", include("content.urls")),
    path("api/", include("modules.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)