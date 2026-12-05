from datetime import date

from django.conf import settings
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from fengyun.permissions import IsClubAdmin, ReadOnlyOrOfficer

from .models import Album, Article, Blessing, Photo
from .serializers import (
    AlbumDetailSerializer,
    AlbumListSerializer,
    ArticleDetailSerializer,
    ArticleListSerializer,
    BlessingSerializer,
    PhotoSerializer,
)


class ArticleViewSet(viewsets.ModelViewSet):
    permission_classes = [ReadOnlyOrOfficer]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ArticleDetailSerializer
        if self.action == "list":
            return ArticleListSerializer
        return ArticleDetailSerializer

    def get_queryset(self):
        qs = Article.objects.all()
        user = self.request.user
        if not (user.is_authenticated and getattr(user, "is_officer", False)):
            qs = qs.filter(is_published=True)
        params = self.request.query_params
        if cat := params.get("category"):
            qs = qs.filter(category=cat)
        if pinned := params.get("pinned"):
            if pinned in ("1", "true"):
                qs = qs.filter(is_pinned=True)
        if kw := params.get("keyword"):
            qs = qs.filter(Q(title__icontains=kw) | Q(summary__icontains=kw))
        return qs

    def retrieve(self, request, *args, **kwargs):
        obj = self.get_object()
        Article.objects.filter(pk=obj.pk).update(views=obj.views + 1)
        obj.views += 1
        return Response(self.get_serializer(obj).data)

    def perform_create(self, serializer):
        serializer.save(
            author=self.request.user,
            published_at=timezone.now(),
        )


class AlbumViewSet(viewsets.ModelViewSet):
    permission_classes = [ReadOnlyOrOfficer]

    def get_serializer_class(self):
        if self.action == "retrieve":
            return AlbumDetailSerializer
        return AlbumListSerializer

    def get_queryset(self):
        # 别名不能叫 photo_count：Album 上是同名 property，annotate 赋值会报 no setter
        qs = Album.objects.annotate(photo_total=Count("photos")).order_by("-taken_on", "-id")
        user = self.request.user
        if not (user.is_authenticated and getattr(user, "is_officer", False)):
            qs = qs.filter(is_published=True)
        return qs

    @action(detail=True, methods=["post"], permission_classes=[ReadOnlyOrOfficer],
            url_path="photos")
    def add_photo(self, request, pk=None):
        album = self.get_object()
        serializer = PhotoSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save(album=album)
        return Response(serializer.data, status=201)


class PhotoViewSet(viewsets.ModelViewSet):
    queryset = Photo.objects.all()
    serializer_class = PhotoSerializer
    permission_classes = [IsClubAdmin]


class BlessingViewSet(viewsets.ModelViewSet):
    serializer_class = BlessingSerializer

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsClubAdmin()]

    def get_queryset(self):
        qs = Blessing.objects.all()
        user = self.request.user
        if not (user.is_authenticated and getattr(user, "is_club_admin", False)):
            qs = qs.filter(status="approved")
        return qs

    def perform_create(self, serializer):
        serializer.save(status="pending")

    @action(detail=True, methods=["post"], permission_classes=[IsClubAdmin])
    def approve(self, request, pk=None):
        obj = self.get_object()
        obj.status = "approved"
        obj.save(update_fields=["status"])
        return Response({"detail": "已通过"})

    @action(detail=True, methods=["post"], permission_classes=[IsClubAdmin])
    def hide(self, request, pk=None):
        obj = self.get_object()
        obj.status = "hidden"
        obj.save(update_fields=["status"])
        return Response({"detail": "已隐藏"})


class SiteOverviewView(APIView):
    """首页与关于页所需的汇总数据。"""

    permission_classes = [AllowAny]

    def get(self, request):
        from activities.models import Activity, Registration, TrainingLog
        from accounts.models import User
        from gear.models import Gear, GearLoan

        today = timezone.localdate()
        upcoming = (
            Activity.objects.filter(status="published", start_time__gte=timezone.now())
            .order_by("start_time")[:4]
        )
        from activities.serializers import ActivityListSerializer

        try:
            anniversary = date.fromisoformat(settings.ANNIVERSARY_DATE)
        except ValueError:
            anniversary = None

        data = {
            "site_name": settings.SITE_NAME,
            "short_name": settings.SITE_SHORT_NAME,
            "established": settings.SITE_ESTABLISHED,
            "theme_color": settings.CLUB_THEME_COLOR,
            "stats": {
                "members": User.objects.filter(is_active=True).count(),
                "activities": Activity.objects.count(),
                "registrations": Registration.objects.count(),
                "training_records": TrainingLog.objects.count(),
                "gear_kinds": Gear.objects.count(),
                "gear_borrowed": GearLoan.objects.filter(status="borrowed").count(),
            },
            "upcoming": ActivityListSerializer(
                upcoming, many=True, context={"request": request}
            ).data,
            "anniversary": {
                "date": anniversary.isoformat() if anniversary else "",
                "days_left": (anniversary - today).days if anniversary else None,
            },
        }
        return Response(data)