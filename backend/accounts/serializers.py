from django.contrib.auth import get_user_model
from rest_framework import serializers

from fengyun.fields import MediaPathField
from fengyun.uploads import media_url

from .models import Department, JoinApplication

User = get_user_model()


class DepartmentSerializer(serializers.ModelSerializer):
    member_count = serializers.IntegerField(source="members.count", read_only=True)

    class Meta:
        model = Department
        fields = [
            "id", "name", "code", "duty", "leader_name", "order",
            "is_active", "member_count",
        ]


class UserSerializer(serializers.ModelSerializer):
    avatar = MediaPathField(required=False, allow_null=True)
    department_name = serializers.CharField(source="department.name", read_only=True, default="")
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    display_name = serializers.CharField(read_only=True)
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "real_name", "display_name", "student_id", "phone",
            "email", "college", "major", "grade", "department", "department_name",
            "position", "role", "role_display", "avatar", "avatar_url", "join_date",
            "points", "is_formal_member", "is_active", "must_change_password",
            "bio", "date_joined",
        ]
        read_only_fields = ["date_joined", "points"]

    def get_avatar_url(self, obj):
        return media_url(obj.avatar, self.context.get("request"))


class UserCreateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=6)

    class Meta:
        model = User
        fields = [
            "id", "username", "password", "real_name", "student_id", "phone",
            "email", "college", "major", "grade", "department", "position", "role",
            "join_date", "is_formal_member", "bio",
        ]

    def validate_student_id(self, value):
        if value and User.objects.filter(student_id=value).exists():
            raise serializers.ValidationError("该学号已存在")
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.must_change_password = True
        user.save()
        return user


class JoinApplicationSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(
        source="department_pref.name", read_only=True, default=""
    )
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = JoinApplication
        fields = [
            "id", "name", "student_id", "college", "grade", "phone", "email",
            "department_pref", "department_name", "outdoor_exp", "reason",
            "status", "status_display", "review_note", "created_at", "reviewed_at",
        ]
        read_only_fields = ["status", "review_note", "reviewed_at"]

    def validate_student_id(self, value):
        if User.objects.filter(student_id=value).exists():
            raise serializers.ValidationError("该学号已是社员，无需重复申请")
        if JoinApplication.objects.filter(
            student_id=value, status=JoinApplication.STATUS_PENDING
        ).exists():
            raise serializers.ValidationError("你已提交过申请，请耐心等待审批")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField()
    new_password = serializers.CharField(min_length=6)


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)
    captcha_key = serializers.CharField()
    captcha_code = serializers.CharField()