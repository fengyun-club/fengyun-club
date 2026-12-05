from django.conf import settings
from django.db import models


class Route(models.Model):
    """线路库：徒步 / 露营 / 攀岩 / 冬训线路，含难度与风险分级。"""

    DIFFICULTY_CHOICES = [(i, f"{i} 级") for i in range(1, 6)]
    RISK_CHOICES = [("low", "低风险"), ("medium", "中风险"), ("high", "高风险")]

    name = models.CharField("线路名称", max_length=80)
    region = models.CharField("所在地区", max_length=80, blank=True)
    distance_km = models.DecimalField("里程(km)", max_digits=6, decimal_places=1, default=0)
    ascent_m = models.IntegerField("累计爬升(m)", default=0)
    max_altitude_m = models.IntegerField("最高海拔(m)", default=0)
    days = models.PositiveSmallIntegerField("建议天数", default=1)
    difficulty = models.PositiveSmallIntegerField(
        "难度等级", choices=DIFFICULTY_CHOICES, default=2
    )
    risk_level = models.CharField("风险等级", max_length=10, choices=RISK_CHOICES, default="low")
    season = models.CharField("适宜季节", max_length=30, blank=True)
    intro = models.TextField("线路简介", blank=True)
    highlights = models.TextField("看点 / 注意事项", blank=True)
    map_url = models.URLField("地图或轨迹链接", blank=True)
    is_active = models.BooleanField("是否启用", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "线路"
        verbose_name_plural = "线路"
        ordering = ["difficulty", "name"]

    def __str__(self):
        return self.name


class Activity(models.Model):
    CATEGORY_CHOICES = [
        ("hiking", "徒步"),
        ("camping", "露营"),
        ("winter", "冬训"),
        ("climbing", "攀岩"),
        ("training", "日常训练"),
        ("meeting", "例会"),
        ("anniversary", "社庆"),
        ("other", "其他"),
    ]
    STATUS_CHOICES = [
        ("draft", "草稿"),
        ("published", "报名中"),
        ("closed", "报名截止"),
        ("finished", "已结束"),
        ("cancelled", "已取消"),
    ]

    title = models.CharField("活动名称", max_length=100)
    category = models.CharField("活动类型", max_length=20, choices=CATEGORY_CHOICES, default="hiking")
    route = models.ForeignKey(
        Route, verbose_name="关联线路", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="activities",
    )
    start_time = models.DateTimeField("开始时间")
    end_time = models.DateTimeField("结束时间", null=True, blank=True)
    location = models.CharField("活动地点", max_length=120, blank=True)
    gathering = models.CharField("集合地点", max_length=120, blank=True)
    capacity = models.PositiveSmallIntegerField("人数上限", default=30)
    signup_deadline = models.DateTimeField("报名截止", null=True, blank=True)
    fee = models.DecimalField("人均费用(元)", max_digits=8, decimal_places=2, default=0)
    difficulty = models.PositiveSmallIntegerField("难度等级", default=2)
    risk_level = models.CharField(
        "风险等级", max_length=10,
        choices=[("low", "低风险"), ("medium", "中风险"), ("high", "高风险")],
        default="low",
    )
    gear_required = models.TextField("装备要求", blank=True)
    risk_note = models.TextField("风险提示", blank=True)
    need_waiver = models.BooleanField("需签署免责声明", default=True)
    points_reward = models.PositiveSmallIntegerField("完赛积分", default=5)
    cover = models.ImageField("封面图", upload_to="activities/%Y%m/", null=True, blank=True)
    summary = models.CharField("一句话简介", max_length=200, blank=True)
    content = models.TextField("活动详情", blank=True)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default="draft")
    is_featured = models.BooleanField("首页推荐", default=False)
    views = models.PositiveIntegerField("浏览量", default=0)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="发布人", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="created_activities",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "活动"
        verbose_name_plural = "活动"
        ordering = ["-start_time"]

    def __str__(self):
        return self.title

    @property
    def approved_count(self):
        return self.registrations.filter(
            status__in=("approved", "checked_in")
        ).count()

    @property
    def is_full(self):
        return self.approved_count >= self.capacity


class Registration(models.Model):
    STATUS_CHOICES = [
        ("pending", "待审核"),
        ("approved", "已通过"),
        ("waitlist", "候补中"),
        ("checked_in", "已签到"),
        ("cancelled", "已取消"),
        ("rejected", "未通过"),
    ]

    activity = models.ForeignKey(
        Activity, verbose_name="活动", on_delete=models.CASCADE, related_name="registrations"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="社员", on_delete=models.CASCADE,
        related_name="registrations",
    )
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default="pending")
    note = models.CharField("备注", max_length=200, blank=True)
    emergency_contact = models.CharField("紧急联系人", max_length=30, blank=True)
    emergency_phone = models.CharField("紧急联系电话", max_length=20, blank=True)
    waiver_signed = models.BooleanField("已签免责声明", default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    checked_in_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "报名记录"
        verbose_name_plural = "报名记录"
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["activity", "user"], name="uniq_activity_user")
        ]

    def __str__(self):
        return f"{self.user} - {self.activity}"


class TrainingLog(models.Model):
    """冬训打卡 / 体能测试记录，户外社团的核心考核数据。"""

    KIND_CHOICES = [
        ("winter", "冬训打卡"),
        ("fitness", "体能测试"),
        ("training", "日常训练"),
        ("other", "其他"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="社员", on_delete=models.CASCADE,
        related_name="training_logs",
    )
    date = models.DateField("日期")
    kind = models.CharField("类型", max_length=20, choices=KIND_CHOICES, default="winter")
    content = models.CharField("项目", max_length=120)
    distance_km = models.DecimalField("距离(km)", max_digits=6, decimal_places=2, default=0)
    ascent_m = models.IntegerField("爬升(m)", default=0)
    duration_min = models.IntegerField("用时(分钟)", default=0)
    note = models.CharField("备注", max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "训练记录"
        verbose_name_plural = "训练记录"
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.user} {self.date} {self.content}"