from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Department
from fengyun.excel import build_xlsx
from fengyun.permissions import IsOfficerOrAbove

from .models import DepartmentModule, Record, RecordSchema
from .permissions import (
    can_edit_record,
    can_edit_schema,
    can_view_module,
    can_view_schema,
    in_department,
    is_admin,
    is_dept_manager,
)
from .registry import CUSTOM_KEY, FIELD_TYPES, module_meta, public_catalog
from .serializers import DeptModuleSerializer, RecordSchemaSerializer, RecordSerializer

User = get_user_model()


def _dept_brief(dept):
    return {"id": dept.id, "name": dept.name, "code": dept.code}


class ModuleCatalogView(APIView):
    """模块市场清单：前端据此渲染可安装的模块卡片。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "modules": public_catalog(),
            "field_types": [{"value": k, "label": v} for k, v in FIELD_TYPES],
            "custom_key": CUSTOM_KEY,
        })


class WorkbenchView(APIView):
    """我的部门工作台：我属于哪些部门、装了哪些模块、有什么待办。"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if is_admin(user):
            depts = Department.objects.filter(is_active=True)
        elif getattr(user, "department_id", None):
            depts = Department.objects.filter(id=user.department_id)
        else:
            depts = Department.objects.none()

        payload = []
        todos = []
        for dept in depts.select_related():
            qs = DepartmentModule.objects.filter(
                department=dept, enabled=True
            ).select_related("department")
            modules = [m for m in qs if can_view_module(user, m)]
            if not modules:
                # 还没配置过的部门，按默认清单展示，避免"工作台全空"
                modules = self._default_modules(user, dept)

            schemas = [
                s for s in RecordSchema.objects.filter(department=dept, is_active=True)
                if can_view_schema(user, s)
            ]
            payload.append({
                **_dept_brief(dept),
                "leader_name": dept.leader_name,
                "is_manager": is_dept_manager(user, dept),
                "modules": [
                    {
                        "id": getattr(m, "id", None),
                        "key": m.module_key,
                        "name": module_meta(m.module_key)["name"],
                        "desc": module_meta(m.module_key)["desc"],
                        "icon": module_meta(m.module_key)["icon"],
                        "url": module_meta(m.module_key)["url"],
                        "visible_to": getattr(m, "visible_to", "dept"),
                    }
                    for m in modules
                ],
                "schemas": [
                    {
                        "id": s.id,
                        "name": s.name,
                        "intro": s.intro,
                        "count": s.records.count(),
                        "pending": s.records.filter(status=s.initial_status).count(),
                    }
                    for s in schemas
                ],
            })
            todos.extend(self._dept_todos(user, dept, modules, schemas))

        return Response({
            "user": {
                "id": user.id,
                "name": user.display_name,
                "role": getattr(user, "role", ""),
                "department": getattr(user, "department", None) and user.department.name,
            },
            "departments": payload,
            "todos": todos[:12],
        })

    def _default_modules(self, user, dept):
        """部门还没配置模块时，按默认推荐给一张"影子清单"（id 为空）。"""
        from .registry import MODULES

        class _Shadow:
            def __init__(self, key):
                self.module_key = key
                self.visible_to = "dept"
                self.id = None

        return [
            _Shadow(m["key"]) for m in MODULES
            if dept.name in m.get("default_on", [])
        ]

    def _dept_todos(self, user, dept, modules, schemas):
        items = []
        keys = {m.module_key for m in modules}

        if "gear" in keys:
            try:
                from gear.models import GearLoan

                overdue = GearLoan.objects.filter(
                    status="borrowed", due_date__lt=timezone.localdate()
                ).count()
                if overdue:
                    items.append({
                        "module": "gear", "department": dept.name,
                        "title": f"装备超期未还 {overdue} 件",
                        "due": "", "url": "/admin/gear", "level": "warning",
                    })
            except Exception:  # pragma: no cover - 装备模块可选
                pass

        if "applications" in keys and is_admin(user):
            try:
                from accounts.models import JoinApplication

                pending = JoinApplication.objects.filter(status="pending").count()
                if pending:
                    items.append({
                        "module": "applications", "department": dept.name,
                        "title": f"入社申请待审批 {pending} 条",
                        "due": "", "url": "/admin/applications", "level": "info",
                    })
            except Exception:  # pragma: no cover
                pass

        for s in schemas:
            pending = s.records.filter(status=s.initial_status).count()
            if pending:
                items.append({
                    "module": "custom", "department": dept.name,
                    "title": f"{s.name} 待处理 {pending} 条",
                    "due": "", "url": f"/admin/records/{s.id}", "level": "info",
                })
        return items


class DepartmentModuleViewSet(viewsets.ModelViewSet):
    serializer_class = DeptModuleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = DepartmentModule.objects.select_related("department")
        user = self.request.user
        dept_id = self.request.query_params.get("department")
        if dept_id:
            qs = qs.filter(department_id=dept_id)
        if not is_admin(user):
            if not getattr(user, "department_id", None):
                return qs.none()
            qs = qs.filter(department_id=user.department_id)
        return qs

    def _guard(self, department):
        if not is_dept_manager(self.request.user, department):
            return Response({"detail": "只有本部门负责人或管理员可以改模块"}, status=403)
        return None

    def create(self, request, *args, **kwargs):
        dept = Department.objects.filter(pk=request.data.get("department")).first()
        if not dept:
            return Response({"detail": "部门不存在"}, status=400)
        if (resp := self._guard(dept)):
            return resp
        key = request.data.get("module_key")
        if not key:
            return Response({"detail": "缺少模块标识"}, status=400)
        if DepartmentModule.objects.filter(department=dept, module_key=key).exists():
            return Response({"detail": "该模块已装在此部门"}, status=400)
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        obj = self.get_object()
        if (resp := self._guard(obj.department)):
            return resp
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if (resp := self._guard(obj.department)):
            return resp
        return super().destroy(request, *args, **kwargs)


class RecordSchemaViewSet(viewsets.ModelViewSet):
    serializer_class = RecordSchemaSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = RecordSchema.objects.select_related("department", "created_by")
        user = self.request.user
        dept_id = self.request.query_params.get("department")
        if dept_id:
            qs = qs.filter(department_id=dept_id)
        if not is_admin(user):
            if getattr(user, "department_id", None):
                qs = qs.filter(department_id=user.department_id)
            else:
                return qs.none()
        return qs

    def create(self, request, *args, **kwargs):
        dept = Department.objects.filter(pk=request.data.get("department")).first()
        if not dept:
            return Response({"detail": "部门不存在"}, status=400)
        if not is_dept_manager(request.user, dept):
            return Response({"detail": "只有本部门负责人或管理员可以建表"}, status=403)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def update(self, request, *args, **kwargs):
        obj = self.get_object()
        if not can_edit_schema(request.user, obj):
            return Response({"detail": "无权修改这张表"}, status=403)
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if not can_edit_schema(request.user, obj):
            return Response({"detail": "无权删除这张表"}, status=403)
        return super().destroy(request, *args, **kwargs)

    @action(detail=False, methods=["get"], permission_classes=[IsOfficerOrAbove])
    def templates(self, request):
        """常用模板：建表时点一下就能用，省得从零配字段。"""
        return Response([
            {
                "name": "赞助跟进表",
                "icon": "handshake",
                "intro": "外联部：从接触到回款的跟进记录",
                "fields": [
                    {"key": "sponsor", "label": "赞助商", "type": "text", "required": True},
                    {"key": "owner", "label": "对接人", "type": "member"},
                    {"key": "amount", "label": "金额（元）", "type": "number"},
                    {"key": "stage", "label": "阶段", "type": "select", "options": [
                        {"value": "contact", "label": "初次接触"},
                        {"value": "intent", "label": "已有意向"},
                        {"value": "signed", "label": "已签约"},
                        {"value": "paid", "label": "已回款"},
                    ]},
                    {"key": "next_at", "label": "下次跟进", "type": "date"},
                ],
                "flow": [
                    {"key": "contact", "label": "初次接触", "color": "default"},
                    {"key": "intent", "label": "已有意向", "color": "gold"},
                    {"key": "signed", "label": "已签约", "color": "blue"},
                    {"key": "paid", "label": "已回款", "color": "green"},
                ],
                "default_view": "board",
            },
            {
                "name": "装备送修记录",
                "icon": "tool",
                "intro": "装备部：谁送去修、修没修好、花了多少",
                "fields": [
                    {"key": "gear_name", "label": "装备", "type": "text", "required": True},
                    {"key": "fault", "label": "故障描述", "type": "textarea"},
                    {"key": "vendor", "label": "维修点", "type": "text"},
                    {"key": "cost", "label": "费用（元）", "type": "number"},
                    {"key": "sent_at", "label": "送修日期", "type": "date"},
                ],
                "flow": [
                    {"key": "sent", "label": "已送修", "color": "gold"},
                    {"key": "fixing", "label": "维修中", "color": "blue"},
                    {"key": "done", "label": "已取回", "color": "green"},
                ],
                "default_view": "list",
            },
            {
                "name": "值班表",
                "icon": "calendar",
                "intro": "秘书处：每周谁在办公室、谁接电话",
                "fields": [
                    {"key": "date", "label": "日期", "type": "date", "required": True},
                    {"key": "person", "label": "值班人", "type": "member", "required": True},
                    {"key": "place", "label": "地点", "type": "text"},
                    {"key": "note", "label": "备注", "type": "textarea"},
                ],
                "flow": [
                    {"key": "planned", "label": "待值班", "color": "gold"},
                    {"key": "done", "label": "已完成", "color": "green"},
                ],
                "default_view": "calendar",
            },
        ])


class RecordViewSet(viewsets.ModelViewSet):
    serializer_class = RecordSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Record.objects.select_related("schema", "schema__department", "created_by")
        user = self.request.user
        schema_id = self.request.query_params.get("schema")
        if schema_id:
            qs = qs.filter(schema_id=schema_id)
        if not is_admin(user):
            dept_id = getattr(user, "department_id", None)
            if not dept_id:
                return qs.none()
            qs = qs.filter(schema__department_id=dept_id)
        if st := self.request.query_params.get("status"):
            qs = qs.filter(status=st)
        return qs

    def _schema_from_request(self, request):
        schema_id = request.data.get("schema") or request.query_params.get("schema")
        return RecordSchema.objects.select_related("department").filter(pk=schema_id).first()

    def create(self, request, *args, **kwargs):
        schema = self._schema_from_request(request)
        if not schema:
            return Response({"detail": "表不存在"}, status=400)
        if not can_view_schema(request.user, schema):
            return Response({"detail": "无权在这张表里新增记录"}, status=403)
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, updated_by=self.request.user)

    def update(self, request, *args, **kwargs):
        obj = self.get_object()
        if not can_edit_record(request.user, obj):
            return Response({"detail": "只能改自己创建的记录"}, status=403)
        kwargs["partial"] = True
        return super().update(request, *args, **kwargs)

    def perform_update(self, serializer):
        serializer.save(updated_by=self.request.user)

    def destroy(self, request, *args, **kwargs):
        obj = self.get_object()
        if not can_edit_record(request.user, obj):
            return Response({"detail": "只能删自己创建的记录"}, status=403)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        """推进状态：只能推到流程里存在的状态，负责人或创建人可推。"""
        record = self.get_object()
        if not can_edit_record(request.user, record):
            return Response({"detail": "无权推进这条记录"}, status=403)
        target = request.data.get("status")
        allowed = {s["key"] for s in record.schema.flow}
        if target not in allowed:
            return Response({"detail": "状态不在这张表的流程里"}, status=400)
        record.status = target
        record.updated_by = request.user
        record.save(update_fields=["status", "updated_by", "updated_at"])
        return Response(RecordSerializer(record, context={"request": request}).data)

    @action(detail=False, methods=["get"])
    def export(self, request):
        schema = self._schema_from_request(request)
        if not schema:
            return Response({"detail": "请指定要导出的表"}, status=400)
        if not can_view_schema(request.user, schema):
            return Response({"detail": "无权导出这张表"}, status=403)

        qs = self.get_queryset().filter(schema=schema)
        fields = schema.fields or []
        status_labels = {s["key"]: s["label"] for s in schema.flow}

        headers = ["标题"] + [f["label"] for f in fields] + ["状态", "创建人", "更新时间"]
        rows = []
        for r in qs:
            data = r.data or {}
            row = [r.title]
            for f in fields:
                value = data.get(f["key"], "")
                if f["type"] == "member" and value:
                    user = User.objects.filter(pk=value).only("real_name", "username").first()
                    value = user.display_name if user else ""
                if isinstance(value, list):
                    value = "、".join(str(v) for v in value)
                if isinstance(value, bool):
                    value = "是" if value else "否"
                row.append(value)
            row.append(status_labels.get(r.status, r.status))
            row.append(r.created_by.display_name if r.created_by else "")
            row.append(timezone.localtime(r.updated_at).strftime("%Y-%m-%d %H:%M"))
            rows.append(row)

        stamp = timezone.localtime().strftime("%Y%m%d%H%M")
        filename = f"峰云社{schema.department.name}-{schema.name}-{stamp}.xlsx"
        return build_xlsx(headers, rows, filename, schema.name[:31])