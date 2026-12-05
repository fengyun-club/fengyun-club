from rest_framework import serializers

from fengyun.fields import MediaPathField
from fengyun.uploads import media_url

from .models import Activity, Registration, Route, TrainingLog


class RouteSerializer(serializers.ModelSerializer):
    difficulty_display = serializers.CharField(source="get_difficulty_display", read_only=True)
    risk_display = serializers.CharField(source="get_risk_level_display", read_only=True)

    class Meta:
        model = Route
        fields = "__all__"


class RegistrationSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.display_name", read_only=True)
    student_id = serializers.CharField(source="user.student_id", read_only=True, default="")
    department = serializers.CharField(
        source="user.department.name", read_only=True, default=""
    )
    phone = serializers.CharField(source="user.phone", read_only=True, default="")
    activity_title = serializers.CharField(source="activity.title", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Registration
        fields = "__all__"
        read_only_fields = ["user", "status", "reviewed_at", "checked_in_at"]


class RegistrationCreateSerializer(serializers.Serializer):
    emergency_contact = serializers.CharField(max_length=30, allow_blank=True, required=False)
    emergency_phone = serializers.CharField(max_length=20, allow_blank=True, required=False)
    note = serializers.CharField(max_length=200, allow_blank=True, required=False)
    waiver_signed = serializers.BooleanField(default=False)


class ActivityListSerializer(serializers.ModelSerializer):
    cover = MediaPathField(required=False, allow_null=True)
    cover_url = serializers.SerializerMethodField()
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    route_name = serializers.CharField(source="route.name", read_only=True, default="")
    approved_count = serializers.IntegerField(read_only=True)
    is_full = serializers.BooleanField(read_only=True)
    days_left = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            "id", "title", "category", "category_display", "cover", "cover_url",
            "start_time", "end_time", "location", "gathering", "capacity",
            "signup_deadline", "fee", "difficulty", "risk_level", "summary",
            "status", "status_display", "is_featured", "views", "route",
            "route_name", "approved_count", "is_full", "days_left", "points_reward",
        ]

    def get_cover_url(self, obj):
        return media_url(obj.cover, self.context.get("request"))

    def get_days_left(self, obj):
        if not obj.signup_deadline:
            return None
        from django.utils import timezone

        delta = obj.signup_deadline - timezone.now()
        return max(delta.days, 0)


class ActivityDetailSerializer(ActivityListSerializer):
    route_detail = RouteSerializer(source="route", read_only=True)
    my_registration = serializers.SerializerMethodField()
    waitlist_count = serializers.SerializerMethodField()

    class Meta(ActivityListSerializer.Meta):
        fields = ActivityListSerializer.Meta.fields + [
            "content", "gear_required", "risk_note", "need_waiver",
            "route_detail", "my_registration", "waitlist_count", "created_at",
        ]

    def get_my_registration(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        reg = obj.registrations.filter(user=request.user).first()
        return RegistrationSerializer(reg).data if reg else None

    def get_waitlist_count(self, obj):
        return obj.registrations.filter(status="waitlist").count()


class TrainingLogSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.display_name", read_only=True)
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)

    class Meta:
        model = TrainingLog
        fields = "__all__"
        read_only_fields = ["user"]