from django.conf import settings
from django.db import models


class Article(models.Model):
    CATEGORY_CHOICES = [
        ("news", "社团新闻"),
        ("notice", "通知公告"),
        ("review", "活动回顾"),
        ("safety", "安全须知"),
        ("anniversary", "社庆专题"),
    ]

    title = models.CharField("标题", max_length=150)
    category = models.CharField("栏目", max_length=20, choices=CATEGORY_CHOICES, default="news")
    cover = models.ImageField("封面图", upload_to="articles/%Y%m/", null=True, blank=True)
    summary = models.CharField("摘要", max_length=300, blank=True)
    content = models.TextField("正文")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="作者", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="articles",
    )
    author_name = models.CharField("署名", max_length=50, blank=True)
    is_published = models.BooleanField("已发布", default=True)
    is_pinned = models.BooleanField("置顶", default=False)
    views = models.PositiveIntegerField("阅读量", default=0)
    published_at = models.DateTimeField("发布时间", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "文章"
        verbose_name_plural = "文章"
        ordering = ["-is_pinned", "-published_at", "-created_at"]

    def __str__(self):
        return self.title


class Album(models.Model):
    title = models.CharField("相册名称", max_length=100)
    activity = models.ForeignKey(
        "activities.Activity", verbose_name="关联活动", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="albums",
    )
    cover = models.ImageField("封面", upload_to="albums/%Y%m/", null=True, blank=True)
    taken_on = models.DateField("拍摄日期", null=True, blank=True)
    intro = models.CharField("简介", max_length=200, blank=True)
    is_published = models.BooleanField("已发布", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "相册"
        verbose_name_plural = "相册"
        ordering = ["-taken_on", "-id"]

    def __str__(self):
        return self.title

    @property
    def photo_count(self):
        return self.photos.count()


class Photo(models.Model):
    album = models.ForeignKey(
        Album, verbose_name="相册", on_delete=models.CASCADE, related_name="photos"
    )
    image = models.ImageField("图片", upload_to="albums/%Y%m/")
    caption = models.CharField("图注", max_length=120, blank=True)
    order = models.PositiveSmallIntegerField("排序", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "照片"
        verbose_name_plural = "照片"
        ordering = ["order", "id"]


class Blessing(models.Model):
    """社庆祝福：兄弟社团、老社员留言与祝福视频征集。"""

    STATUS_CHOICES = [("pending", "待审核"), ("approved", "已展示"), ("hidden", "已隐藏")]

    name = models.CharField("姓名/称呼", max_length=50)
    org = models.CharField("单位/社团", max_length=80, blank=True)
    content = models.TextField("祝福内容", blank=True)
    video_url = models.URLField("祝福视频链接", blank=True)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "社庆祝福"
        verbose_name_plural = "社庆祝福"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name}的祝福"