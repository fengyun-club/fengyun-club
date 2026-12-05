"""按部门名称给部门装默认模块；--demo 顺带建两张示例自建表和几条记录。"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Department
from modules.models import DepartmentModule, Record, RecordSchema
from modules.registry import MODULES

User = get_user_model()


DEMO_SCHEMAS = {
    "外联部": {
        "name": "赞助跟进表",
        "icon": "handshake",
        "intro": "从接触到回款的跟进记录",
        "fields": [
            {"key": "sponsor", "label": "赞助商", "type": "text", "required": True, "options": []},
            {"key": "owner", "label": "对接人", "type": "member", "required": False, "options": []},
            {"key": "amount", "label": "金额（元）", "type": "number", "required": False, "options": []},
            {"key": "stage", "label": "阶段", "type": "select", "required": False, "options": [
                {"value": "contact", "label": "初次接触"},
                {"value": "intent", "label": "已有意向"},
                {"value": "signed", "label": "已签约"},
                {"value": "paid", "label": "已回款"},
            ]},
            {"key": "next_at", "label": "下次跟进", "type": "date", "required": False, "options": []},
        ],
        "flow": [
            {"key": "contact", "label": "初次接触", "color": "default"},
            {"key": "intent", "label": "已有意向", "color": "gold"},
            {"key": "signed", "label": "已签约", "color": "blue"},
            {"key": "paid", "label": "已回款", "color": "green"},
        ],
        "default_view": "board",
        "records": [
            {"sponsor": "西山户外用品（示例）", "amount": 3000, "stage": "intent", "status": "intent"},
            {"sponsor": "校园咖啡（示例）", "amount": 1500, "stage": "signed", "status": "signed"},
            {"sponsor": "本地登山协会（示例）", "amount": 0, "stage": "contact", "status": "contact"},
        ],
    },
    "秘书处": {
        "name": "值班表",
        "icon": "calendar",
        "intro": "每周谁在办公室、谁接电话",
        "fields": [
            {"key": "date", "label": "日期", "type": "date", "required": True, "options": []},
            {"key": "person", "label": "值班人", "type": "member", "required": True, "options": []},
            {"key": "place", "label": "地点", "type": "text", "required": False, "options": []},
            {"key": "note", "label": "备注", "type": "textarea", "required": False, "options": []},
        ],
        "flow": [
            {"key": "planned", "label": "待值班", "color": "gold"},
            {"key": "done", "label": "已完成", "color": "green"},
        ],
        "default_view": "calendar",
        "records": [],
    },
}


class Command(BaseCommand):
    help = "按部门装默认模块（可选生成示例自建表）"

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="同时生成示例自建表与记录")

    @transaction.atomic
    def handle(self, *args, **options):
        created_modules = 0
        for dept in Department.objects.all():
            keys = [m["key"] for m in MODULES if dept.name in m.get("default_on", [])]
            for idx, key in enumerate(keys):
                _, created = DepartmentModule.objects.get_or_create(
                    department=dept,
                    module_key=key,
                    defaults={"order": idx, "visible_to": "dept"},
                )
                created_modules += 1 if created else 0
        self.stdout.write(f"部门模块：新增 {created_modules} 条")

        if options["demo"]:
            admin = User.objects.filter(is_superuser=True).first() or User.objects.first()
            for dept_name, spec in DEMO_SCHEMAS.items():
                dept = Department.objects.filter(name=dept_name).first()
                if not dept:
                    self.stdout.write(f"跳过：找不到部门 {dept_name}")
                    continue
                schema, created = RecordSchema.objects.get_or_create(
                    department=dept,
                    name=spec["name"],
                    defaults={
                        "icon": spec["icon"],
                        "intro": spec["intro"],
                        "fields": spec["fields"],
                        "flow": spec["flow"],
                        "default_view": spec["default_view"],
                        "created_by": admin,
                    },
                )
                if not created:
                    continue
                for item in spec["records"]:
                    status = item.pop("status", schema.initial_status)
                    Record.objects.create(
                        schema=schema, data=item, status=status, created_by=admin, updated_by=admin
                    )
                self.stdout.write(f"示例表：{dept.name}·{schema.name}")