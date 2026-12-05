from django.contrib.auth.models import AbstractUser
from django.db import models


class Department(models.Model):
    """社团部门：外联部、后勤部、宣传部、训练部……"""

    name = models.CharField("部门名称", max_length=50, unique=True)
    code = models.CharField("部门代号", max_length=20, blank=True)
    duty = models.TextField("主要职责", blank=True)
    leader_name = models.CharField("现任负责人", max_length=50, blank=True)
    order = models.PositiveSmallIntegerField("排序", default=0)
    is_active = models.BooleanField("是否启用", default=True)

    class Meta:
        verbose_name = "部门"
        verbose_name_plural = "部门"
        ordering = ["order", "id"]

    def __str__(self):
        return self.name


class User(AbstractUser):
    ROLE_ADMIN = "admin"
    ROLE_OFFICER = "officer"
    ROLE_MEMBER = "member"
    ROLE_CHOICES = [
        (ROLE_ADMIN, "管理员"),
        (ROLE_OFFICER, "部门干事"),
        (ROLE_MEMBER, "普通社员"),
    ]

    real_name = models.CharField("姓名", max_length=30, blank=True)
    student_id = models.CharField(
        "学号", max_length=20, unique=True, null=True, blank=True
    )
    phone = models.CharField("手机号", max_length=20, blank=True)
    college = models.CharField("学院", max_length=60, blank=True)
    major = models.CharField("专业", max_length=60, blank=True)
    grade = models.CharField("年级", max_length=10, blank=True)
    department = models.ForeignKey(
        Department, verbose_name="所属部门", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="members",
    )
    position = models.CharField("社内职务", max_length=30, blank=True)
    role = models.CharField("系统角色", max_length=20, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    avatar = models.ImageField("头像", upload_to="avatars/%Y%m/", null=True, blank=True)
    join_date = models.DateField("入社日期", null=True, blank=True)
    is_formal_member = models.BooleanField("是否正式社员", default=True)
    points = models.IntegerField("活动积分", default=0)
    bio = models.CharField("一句话简介", max_length=120, blank=True)
    must_change_password = models.BooleanField("首次登录需改密", default=False)

    class Meta:
        verbose_name = "社员"
        verbose_name_plural = "社员"
        ordering = ["-date_joined"]

    def __str__(self):
        return self.display_name

    @property
    def display_name(self):
        return self.real_name or self.username

    @property
    def is_club_admin(self):
        return self.is_superuser or self.role == self.ROLE_ADMIN

    @property
    def is_officer(self):
        return self.role in (self.ROLE_ADMIN, self.ROLE_OFFICER)


class JoinApplication(models.Model):
    """入社申请：访客在线填写，管理员审批后自动建号。"""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "待审批"),
        (STATUS_APPROVED, "已通过"),
        (STATUS_REJECTED, "未通过"),
    ]

    name = models.CharField("姓名", max_length=30)
    student_id = models.CharField("学号", max_length=20, unique=True)
    college = models.CharField("学院", max_length=60, blank=True)
    grade = models.CharField("年级", max_length=10, blank=True)
    phone = models.CharField("手机号", max_length=20)
    email = models.EmailField("邮箱", blank=True)
    department_pref = models.ForeignKey(
        Department, verbose_name="意向部门", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="applications",
    )
    outdoor_exp = models.TextField("户外经历", blank=True)
    reason = models.TextField("申请理由", blank=True)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    review_note = models.CharField("审批意见", max_length=200, blank=True)
    reviewer = models.ForeignKey(
        User, verbose_name="审批人", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="reviewed_applications",
    )
    reviewed_at = models.DateTimeField("审批时间", null=True, blank=True)
    created_at = models.DateTimeField("提交时间", auto_now_add=True)

    class Meta:
        verbose_name = "入社申请"
        verbose_name_plural = "入社申请"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name}({self.student_id})"