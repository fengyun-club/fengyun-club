import random
import string

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.cache import cache
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from fengyun.excel import build_xlsx
from fengyun.notify import notify_join_approved, notify_new_application
from fengyun.permissions import IsClubAdmin, IsOfficerOrAbove
from fengyun.uploads import UploadError, clean_media_path

from .captcha import generate_captcha, verify_captcha
from .models import Department, JoinApplication
from .serializers import (
    ChangePasswordSerializer,
    DepartmentSerializer,
    JoinApplicationSerializer,
    LoginSerializer,
    UserCreateSerializer,
    UserSerializer,
)

User = get_user_model()


def issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


def client_ip(request) -> str:
    """取真实客户端 IP：nginx 会写 X-Forwarded-For，取第一个。"""
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


class CaptchaView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        key, image = generate_captcha()
        return Response({"key": key, "image": image})


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if not verify_captcha(data["captcha_key"], data["captcha_code"]):
            return Response({"detail": "验证码错误或已过期"}, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(username=data["username"], password=data["password"])
        if user is None:
            return Response({"detail": "账号或密码错误"}, status=status.HTTP_400_BAD_REQUEST)
        if not user.is_active:
            return Response({"detail": "账号已被停用，请联系管理员"}, status=status.HTTP_403_FORBIDDEN)

        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])

        payload = issue_tokens(user)
        payload["user"] = UserSerializer(user, context={"request": request}).data
        return Response(payload)


class MeView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        allowed = ("real_name", "phone", "email", "college", "major", "grade", "bio")
        for field in allowed:
            if field in request.data:
                setattr(request.user, field, request.data[field])

        if "avatar" in request.data:
            raw = request.data.get("avatar") or ""
            try:
                request.user.avatar = clean_media_path(raw) if raw else None
            except UploadError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        request.user.save()
        return Response(UserSerializer(request.user, context={"request": request}).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        s = ChangePasswordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        if not request.user.check_password(s.validated_data["old_password"]):
            return Response({"detail": "原密码不正确"}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(s.validated_data["new_password"])
        request.user.must_change_password = False
        request.user.save()
        return Response({"detail": "密码已更新，请重新登录"})


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        return [IsClubAdmin()]


class MemberViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_permissions(self):
        if self.action in ("list", "retrieve", "export"):
            return [IsOfficerOrAbove()]
        if self.action == "me":
            return [IsAuthenticated()]
        return [IsClubAdmin()]

    def get_queryset(self):
        qs = User.objects.select_related("department").all()
        params = self.request.query_params
        if dept := params.get("department"):
            qs = qs.filter(department_id=dept)
        if role := params.get("role"):
            qs = qs.filter(role=role)
        if grade := params.get("grade"):
            qs = qs.filter(grade=grade)
        if kw := params.get("keyword"):
            qs = qs.filter(
                Q(real_name__icontains=kw)
                | Q(student_id__icontains=kw)
                | Q(username__icontains=kw)
                | Q(phone__icontains=kw)
            )
        if active := params.get("is_active"):
            qs = qs.filter(is_active=active in ("1", "true", "True"))
        return qs

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer

    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        qs = self.get_queryset()
        by_role = {row["role"]: row["c"] for row in qs.values("role").annotate(c=Count("id"))}
        by_dept = list(
            Department.objects.annotate(c=Count("members")).values("name", "c").order_by("-c")
        )
        return Response(
            {
                "total": qs.count(),
                "active": qs.filter(is_active=True).count(),
                "by_role": by_role,
                "by_department": by_dept,
            }
        )

    @action(detail=True, methods=["post"], url_path="reset-password")
    def reset_password(self, request, pk=None):
        user = self.get_object()
        new_pwd = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
        user.set_password(new_pwd)
        user.must_change_password = True
        user.save()
        return Response({"detail": "密码已重置", "password": new_pwd})

    @action(detail=False, methods=["get"])
    def export(self, request):
        qs = self.get_queryset()
        headers = ["姓名", "学号", "用户名", "部门", "职务", "角色", "学院", "年级",
                   "手机号", "邮箱", "入社日期", "积分", "状态"]
        rows = [
            [
                u.display_name, u.student_id or "", u.username,
                u.department.name if u.department else "", u.position,
                u.get_role_display(), u.college, u.grade, u.phone, u.email,
                u.join_date.strftime("%Y-%m-%d") if u.join_date else "",
                u.points, "正常" if u.is_active else "停用",
            ]
            for u in qs
        ]
        stamp = timezone.localtime().strftime("%Y%m%d%H%M")
        return build_xlsx(headers, rows, f"峰云社社员名单-{stamp}.xlsx", "社员名单")


class JoinApplicationViewSet(viewsets.ModelViewSet):
    queryset = JoinApplication.objects.select_related("department_pref", "reviewer").all()
    serializer_class = JoinApplicationSerializer

    def get_permissions(self):
        if self.action == "create":
            return [AllowAny()]
        if self.action in ("approve", "reject"):
            return [IsClubAdmin()]
        return [IsClubAdmin()]

    def create(self, request, *args, **kwargs):
        ip = client_ip(request)
        cache_key = f"join-ip:{ip}"
        hits = cache.get(cache_key, 0)
        limit = getattr(settings, "JOIN_RATE_LIMIT", 3)
        if hits >= limit:
            return Response(
                {"detail": "提交过于频繁，请一小时后再试，或直接联系招新负责人"},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        application = serializer.save()
        cache.set(cache_key, hits + 1, 3600)
        notify_new_application(application)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def get_queryset(self):
        qs = super().get_queryset()
        if st := self.request.query_params.get("status"):
            qs = qs.filter(status=st)
        if kw := self.request.query_params.get("keyword"):
            qs = qs.filter(
                Q(name__icontains=kw) | Q(student_id__icontains=kw) | Q(phone__icontains=kw)
            )
        return qs

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        application = self.get_object()
        if application.status != JoinApplication.STATUS_PENDING:
            return Response({"detail": "该申请已处理"}, status=status.HTTP_400_BAD_REQUEST)

        if User.objects.filter(student_id=application.student_id).exists():
            return Response({"detail": "该学号已存在社员账号"}, status=status.HTTP_400_BAD_REQUEST)

        raw_pwd = "fy" + "".join(random.choices(string.digits, k=6))
        user = User(
            username=application.student_id,
            real_name=application.name,
            student_id=application.student_id,
            phone=application.phone,
            email=application.email,
            college=application.college,
            grade=application.grade,
            department=application.department_pref,
            role=User.ROLE_MEMBER,
            join_date=timezone.localdate(),
            must_change_password=True,
        )
        user.set_password(raw_pwd)
        user.save()

        application.status = JoinApplication.STATUS_APPROVED
        application.reviewer = request.user
        application.reviewed_at = timezone.now()
        application.review_note = request.data.get("note", "")
        application.save()

        notify_join_approved(application, user.username, raw_pwd)

        return Response(
            {
                "detail": "已通过，账号已创建",
                "username": user.username,
                "initial_password": raw_pwd,
                "mail_sent": bool(application.email),
            }
        )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        application = self.get_object()
        application.status = JoinApplication.STATUS_REJECTED
        application.reviewer = request.user
        application.reviewed_at = timezone.now()
        application.review_note = request.data.get("note", "暂不符合本次招新要求")
        application.save()
        return Response({"detail": "已标记为未通过"})