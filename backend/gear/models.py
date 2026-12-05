from django.conf import settings
from django.db import models


class Gear(models.Model):
    CATEGORY_CHOICES = [
        ("tent", "帐篷"),
        ("sleeping", "睡袋/防潮垫"),
        ("pack", "背包"),
        ("pole", "登山杖"),
        ("crampon", "冰爪/冰镐"),
        ("helmet", "头盔"),
        ("rope", "绳索/安全带"),
        ("stove", "炉具/锅具"),
        ("light", "头灯/照明"),
        ("other", "其他"),
    ]
    STATUS_CHOICES = [
        ("normal", "可借"),
        ("repair", "维修中"),
        ("scrapped", "已报废"),
    ]

    name = models.CharField("装备名称", max_length=80)
    category = models.CharField("类别", max_length=20, choices=CATEGORY_CHOICES, default="other")
    brand = models.CharField("品牌", max_length=50, blank=True)
    model = models.CharField("型号/规格", max_length=80, blank=True)
    quantity_total = models.PositiveIntegerField("总数量", default=1)
    quantity_available = models.PositiveIntegerField("可借数量", default=1)
    location = models.CharField("存放位置", max_length=100, blank=True)
    keeper = models.CharField("责任人", max_length=30, blank=True)
    purchase_date = models.DateField("购入日期", null=True, blank=True)
    unit_value = models.DecimalField("单价(元)", max_digits=8, decimal_places=2, default=0)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default="normal")
    image = models.ImageField("照片", upload_to="gear/%Y%m/", null=True, blank=True)
    note = models.CharField("备注", max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "装备"
        verbose_name_plural = "装备"
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name}({self.get_category_display()})"

    @property
    def borrowed_count(self):
        return self.quantity_total - self.quantity_available


class GearLoan(models.Model):
    STATUS_CHOICES = [
        ("borrowed", "借出中"),
        ("returned", "已归还"),
        ("overdue", "已超期"),
        ("damaged", "损坏赔付"),
        ("lost", "遗失"),
    ]

    gear = models.ForeignKey(
        Gear, verbose_name="装备", on_delete=models.CASCADE, related_name="loans"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="借用人", on_delete=models.CASCADE,
        related_name="gear_loans",
    )
    activity = models.ForeignKey(
        "activities.Activity", verbose_name="关联活动", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="gear_loans",
    )
    quantity = models.PositiveSmallIntegerField("数量", default=1)
    borrow_date = models.DateField("借出日期")
    due_date = models.DateField("应归还日期")
    return_date = models.DateField("实际归还日期", null=True, blank=True)
    status = models.CharField("状态", max_length=20, choices=STATUS_CHOICES, default="borrowed")
    deposit = models.DecimalField("押金(元)", max_digits=8, decimal_places=2, default=0)
    damage_note = models.CharField("损坏/遗失说明与赔付", max_length=200, blank=True)
    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="经办人", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="operated_loans",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "装备借还"
        verbose_name_plural = "装备借还"
        ordering = ["-borrow_date", "-id"]

    def __str__(self):
        return f"{self.gear.name} x{self.quantity} - {self.user}"

    @property
    def is_overdue(self):
        from django.utils import timezone

        return self.status == "borrowed" and self.due_date < timezone.localdate()