from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from fengyun.excel import build_xlsx
from fengyun.notify import notify_activity_waitlist_promoted
from fengyun.permissions import IsClubAdmin, IsOfficerOrAbove, ReadOnlyOrOfficer

from .models import Activity, Registration, Route, TrainingLog
from .serializers import (
    ActivityDetailSerializer,
    ActivityListSerializer,
    RegistrationCreateSerializer,
    RegistrationSerializer,
    RouteSerializer,
    TrainingLogSerializer,
)


class RouteViewSet(viewsets.ModelViewSet):
    queryset = Route.objects.all()
    serializer_class = RouteSerializer
    permission_classes = [ReadOnlyOrOfficer]

    def get_queryset(self):
        qs = Route.objects.all()
        if not self.request.user.is_authenticated or not getattr(
            self.request.user, "is_officer", False
        ):
            qs = qs.filter(is_active=True)
        if diff := self.request.query_params.get("difficulty"):
            qs = qs.filter(difficulty=diff)
        if kw := self.request.query_params.get("keyword"):
            qs = qs.filter(Q(name__icontains=kw) | Q(region__icontains=kw))
        return qs


class ActivityViewSet(viewsets.ModelViewSet):
    permission_classes = [ReadOnlyOrOfficer]

    def get_serializer_class(self):
        if self.action in ("list",):
            return ActivityListSerializer
        if self.action in ("retrieve",):
            return ActivityDetailSerializer
        return ActivityDetailSerializer

    def get_queryset(self):
        qs = Activity.objects.select_related("route", "created_by").annotate(
            _approved=Count(
                "registrations",
                filter=Q(registrations__status__in=("approved", "checked_in")),
            )
        ).order_by("-start_time")
        user = self.request.user
        is_staff = user.is_authenticated and getattr(user, "is_officer", False)
        if not is_staff:
            qs = qs.filter(status__in=("published", "closed", "finished"))

        params = self.request.query_params
        if cat := params.get("category"):
            qs = qs.filter(category=cat)
        if st := params.get("status"):
            qs = qs.filter(status=st)
        if featured := params.get("featured"):
            qs = qs.filter(is_featured=featured in ("1", "true"))
        if upcoming := params.get("upcoming"):
            if upcoming in ("1", "true"):
                qs = qs.filter(start_time__gte=timezone.now())
        if kw := params.get("keyword"):
            qs = qs.filter(Q(title__icontains=kw) | Q(location__icontains=kw))
        return qs

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        Activity.objects.filter(pk=instance.pk).update(views=instance.views + 1)
        instance.views += 1
        return Response(self.get_serializer(instance).data)

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated])
    def signup(self, request, pk=None):
        activity = self.get_object()
        s = RegistrationCreateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data

        if activity.status != "published":
            return Response({"detail": "该活动当前不接受报名"}, status=400)
        if activity.signup_deadline and timezone.now() > activity.signup_deadline:
            return Response({"detail": "报名已截止"}, status=400)
        if activity.need_waiver and not data.get("waiver_signed"):
            return Response({"detail": "请先阅读并勾选免责声明"}, status=400)
        if activity.registrations.filter(
            user=request.user, status__in=("pending", "approved", "waitlist", "checked_in")
        ).exists():
            return Response({"detail": "你已报名该活动"}, status=400)

        with transaction.atomic():
            approved = activity.registrations.filter(
                status__in=("approved", "checked_in")
            ).count()
            if approved < activity.capacity:
                reg_status = "approved"
            else:
                reg_status = "waitlist"

            reg = Registration.objects.create(
                activity=activity,
                user=request.user,
                status=reg_status,
                note=data.get("note", ""),
                emergency_contact=data.get("emergency_contact", ""),
                emergency_phone=data.get("emergency_phone", ""),
                waiver_signed=data.get("waiver_signed", False),
            )

        tip = "报名成功" if reg_status == "approved" else "名额已满，已进入候补队列"
        return Response({"detail": tip, "registration": RegistrationSerializer(reg).data})

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated],
            url_path="cancel-signup")
    def cancel_signup(self, request, pk=None):
        activity = self.get_object()
        reg = activity.registrations.filter(
            user=request.user, status__in=("pending", "approved", "waitlist")
        ).first()
        if not reg:
            return Response({"detail": "没有可取消的报名"}, status=400)

        was_approved = reg.status == "approved"
        reg.status = "cancelled"
        reg.save(update_fields=["status"])

        if was_approved:
            nxt = activity.registrations.filter(status="waitlist").order_by("created_at").first()
            if nxt:
                nxt.status = "approved"
                nxt.reviewed_at = timezone.now()
                nxt.save(update_fields=["status", "reviewed_at"])
                notify_activity_waitlist_promoted(activity, nxt)

        return Response({"detail": "已取消报名"})

    @action(detail=True, methods=["post"], permission_classes=[IsOfficerOrAbove],
            url_path="checkin/(?P<reg_id>[^/.]+)")
    def checkin(self, request, pk=None, reg_id=None):
        activity = self.get_object()
        reg = activity.registrations.filter(pk=reg_id).first()
        if not reg:
            return Response({"detail": "报名记录不存在"}, status=404)
        if reg.status == "checked_in":
            return Response({"detail": "该社员已签到"})

        # 条件更新：并发重复点击只有一次能把状态改成 checked_in，避免积分被加两次
        with transaction.atomic():
            updated = Registration.objects.filter(
                pk=reg.pk, status__in=("approved", "pending", "waitlist")
            ).update(status="checked_in", checked_in_at=timezone.now())
            if not updated:
                return Response({"detail": "该社员已签到或报名状态不允许签到"})

            user = reg.user
            user.points = (user.points or 0) + activity.points_reward
            user.save(update_fields=["points"])

        return Response({"detail": f"签到成功，积分 +{activity.points_reward}"})

    @action(detail=True, methods=["get"], permission_classes=[IsOfficerOrAbove])
    def export(self, request, pk=None):
        activity = self.get_object()
        regs = activity.registrations.select_related("user", "user__department").all()
        headers = ["姓名", "学号", "部门", "手机号", "状态", "紧急联系人",
                   "紧急联系电话", "免责声明", "报名时间", "签到时间"]
        rows = [
            [
                r.user.display_name, r.user.student_id or "",
                r.user.department.name if r.user.department else "",
                r.user.phone, r.get_status_display(), r.emergency_contact,
                r.emergency_phone, "是" if r.waiver_signed else "否",
                timezone.localtime(r.created_at).strftime("%Y-%m-%d %H:%M") if r.created_at else "",
                timezone.localtime(r.checked_in_at).strftime("%Y-%m-%d %H:%M")
                if r.checked_in_at else "",
            ]
            for r in regs
        ]
        return build_xlsx(
            headers, rows, f"{activity.title}-报名名单.xlsx", "报名名单"
        )

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated],
            url_path="mine")
    def mine(self, request):
        qs = Activity.objects.filter(
            registrations__user=request.user,
            registrations__status__in=("pending", "approved", "waitlist", "checked_in"),
        ).distinct()
        return Response(
            ActivityListSerializer(qs, many=True, context={"request": request}).data
        )


class RegistrationViewSet(viewsets.ModelViewSet):
    queryset = Registration.objects.select_related("user", "user__department", "activity")
    serializer_class = RegistrationSerializer

    def get_permissions(self):
        if self.action in ("list", "retrieve", "review", "export"):
            return [IsOfficerOrAbove()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        if act := params.get("activity"):
            qs = qs.filter(activity_id=act)
        if st := params.get("status"):
            qs = qs.filter(status=st)
        if kw := params.get("keyword"):
            qs = qs.filter(
                Q(user__real_name__icontains=kw) | Q(user__student_id__icontains=kw)
            )
        return qs

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        reg = self.get_object()
        target = request.data.get("status")
        if target not in ("approved", "rejected", "waitlist"):
            return Response({"detail": "非法的状态值"}, status=400)

        if target == "approved":
            # 名额已满时不允许手工塞进正式名单，自动转为候补，保持队列一致
            approved = reg.activity.registrations.filter(
                status__in=("approved", "checked_in")
            ).exclude(pk=reg.pk).count()
            if approved >= reg.activity.capacity:
                target = "waitlist"

        reg.status = target
        reg.reviewed_at = timezone.now()
        reg.save(update_fields=["status", "reviewed_at"])
        return Response(
            {
                "detail": "名额已满，已转入候补" if target == "waitlist" else "已更新",
                **RegistrationSerializer(reg).data,
            }
        )

    @action(detail=False, methods=["get"])
    def export(self, request):
        qs = self.get_queryset()
        headers = ["活动", "姓名", "学号", "状态", "紧急联系人", "紧急电话", "报名时间"]
        rows = [
            [
                r.activity.title, r.user.display_name, r.user.student_id or "",
                r.get_status_display(), r.emergency_contact, r.emergency_phone,
                timezone.localtime(r.created_at).strftime("%Y-%m-%d %H:%M"),
            ]
            for r in qs
        ]
        stamp = timezone.localtime().strftime("%Y%m%d%H%M")
        return build_xlsx(headers, rows, f"峰云社报名汇总-{stamp}.xlsx", "报名汇总")


class TrainingLogViewSet(viewsets.ModelViewSet):
    serializer_class = TrainingLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = TrainingLog.objects.select_related("user")
        user = self.request.user
        if not getattr(user, "is_officer", False):
            qs = qs.filter(user=user)
        if uid := self.request.query_params.get("user"):
            qs = qs.filter(user_id=uid)
        if kind := self.request.query_params.get("kind"):
            qs = qs.filter(kind=kind)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=["get"], url_path="stats")
    def stats(self, request):
        qs = self.get_queryset()
        rows = (
            qs.values("user__id", "user__real_name", "user__student_id")
            .annotate(
                times=Count("id"),
                distance=Sum("distance_km"),
                ascent=Sum("ascent_m"),
            )
            .order_by("-times")
        )
        return Response(list(rows))