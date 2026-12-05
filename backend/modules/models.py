from django.conf import settings
from django.db import models

from .registry import CUSTOM_KEY


class DepartmentModule(models.Model):
    """某个部门装了哪个模块，以及它自己的参数。

    config 里只放这个部门关心的开关，比如
    {"retire_years": {"rope": 5}, "visible_to": "dept"}。
    """

    VISIBLE_ALL = "all"
    VISIBLE_DEPT = "dept"
    VISIBLE_LEADER = "leader"
    VISIBLE_CHOICES = [
        (VISIBLE_ALL, "全体社员可见"),
        (VISIBLE_DEPT, "仅本部门可见"),
        (VISIBLE_LEADER, "仅负责人可见"),
    ]

    department = models.ForeignKey(
        "accounts.Department", verbose_name="部门",
        on_delete=models.CASCADE, related_name="modules",
    )
    module_key = models.CharField("模块标识", max_length=40)
    enabled = models.BooleanField("是否启用", default=True)
    config = models.JSONField("部门参数", default=dict, blank=True)
    visible_to = models.CharField(
        "可见范围", max_length=10, choices=VISIBLE_CHOICES, default=VISIBLE_DEPT
    )
    order = models.PositiveSmallIntegerField("排序", default=0)
    created_at = models.DateTimeField("配置时间", auto_now_add=True)

    class Meta:
        verbose_name = "部门模块"
        verbose_name_plural = "部门模块"
        ordering = ["order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["department", "module_key"], name="uniq_dept_module"
            )
        ]

    def __str__(self):
        return f"{self.department.name}·{self.module_key}"


class RecordSchema(models.Model):
    """部门自建的一张"表"：字段、状态流、默认视图。"""

    VIEW_LIST = "list"
    VIEW_BOARD = "board"
    VIEW_CALENDAR = "calendar"
    VIEW_CHOICES = [
        (VIEW_LIST, "列表"),
        (VIEW_BOARD, "看板"),
        (VIEW_CALENDAR, "日历"),
    ]

    department = models.ForeignKey(
        "accounts.Department", verbose_name="所属部门",
        on_delete=models.CASCADE, related_name="record_schemas",
    )
    name = models.CharField("表名", max_length=40)
    icon = models.CharField("图标", max_length=20, blank=True, default="table")
    intro = models.CharField("说明", max_length=120, blank=True)
    # [{key,label,type,required,options:[{value,label}]}]
    fields = models.JSONField("字段定义", default=list)
    # [{key,label,color}]，第一个是初始状态
    flow = models.JSONField("状态流", default=list)
    default_view = models.CharField(
        "默认视图", max_length=10, choices=VIEW_CHOICES, default=VIEW_LIST
    )
    is_active = models.BooleanField("是否启用", default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="创建人", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "自建记录表"
        verbose_name_plural = "自建记录表"
        ordering = ["department_id", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["department", "name"], name="uniq_dept_schema_name"
            )
        ]

    def __str__(self):
        return f"{self.department.name}·{self.name}"

    @property
    def initial_status(self):
        return self.flow[0]["key"] if self.flow else "new"

    @property
    def status_map(self):
        return {s["key"]: s for s in (self.flow or [])}

    def field_map(self):
        return {f["key"]: f for f in (self.fields or [])}


class Record(models.Model):
    """自建表里的一条记录。data 是 {字段key: 值}。"""

    schema = models.ForeignKey(
        RecordSchema, verbose_name="所属表", on_delete=models.CASCADE, related_name="records"
    )
    data = models.JSONField("内容", default=dict, blank=True)
    status = models.CharField("状态", max_length=20, default="new")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="创建人", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="最后修改人", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        verbose_name = "记录"
        verbose_name_plural = "记录"
        ordering = ["-updated_at", "-id"]

    def __str__(self):
        return f"{self.schema.name}#{self.pk}"

    def save(self, *args, **kwargs):
        # 没给状态、或者状态不在流程里，一律回落到流程的第一个状态
        valid = {s["key"] for s in (self.schema.flow or [])}
        if not self.status or (valid and self.status not in valid):
            self.status = self.schema.initial_status
        super().save(*args, **kwargs)

    @property
    def title(self):
        """取第一个文本字段当标题，列表和看板都用它。"""
        for f in self.schema.fields or []:
            if f.get("type") in ("text", "select"):
                value = (self.data or {}).get(f["key"])
                if value:
                    return str(value)
        return f"{self.schema.name} #{self.pk}"


CUSTOM = CUSTOM_KEY