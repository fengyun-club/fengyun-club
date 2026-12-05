from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    DepartmentModuleViewSet,
    ModuleCatalogView,
    RecordSchemaViewSet,
    RecordViewSet,
    WorkbenchView,
)

router = DefaultRouter()
router.register("dept-modules", DepartmentModuleViewSet, basename="dept-module")
router.register("record-schemas", RecordSchemaViewSet, basename="record-schema")
router.register("records", RecordViewSet, basename="record")

urlpatterns = [
    path("module-catalog/", ModuleCatalogView.as_view(), name="module-catalog"),
    path("workbench/", WorkbenchView.as_view(), name="workbench"),
    path("", include(router.urls)),
]