from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import DepartmentModule, Record, RecordSchema
from .registry import FIELD_TYPE_KEYS, module_meta

User = get_user_model()


class DepartmentBriefSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    code = serializers.CharField()


class DeptModuleSerializer(serializers.ModelSerializer):
    module_name = serializers.SerializerMethodField()
    desc = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()
    category_label = serializers.SerializerMethodField()
    url = serializers.SerializerMethodField()
    icon = serializers.SerializerMethodField()
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = DepartmentModule
        fields = [
            "id", "department", "department_name", "module_key", "module_name",
            "enabled", "config", "visible_to", "order",
            "desc", "category", "category_label", "url", "icon",
        ]

    def _meta(self, obj):
        return module_meta(obj.module_key)

    def get_module_name(self, obj):
        return self._meta(obj)["name"]

    def get_desc(self, obj):
        return self._meta(obj)["desc"]

    def get_category(self, obj):
        return self._meta(obj)["category"]

    def get_category_label(self, obj):
        from .registry import CATEGORY_LABELS

        return CATEGORY_LABELS.get(self._meta(obj)["category"], "其他")

    def get_url(self, obj):
        return self._meta(obj)["url"]

    def get_icon(self, obj):
        return self._meta(obj)["icon"]


def _normalize_fields(raw_fields):
    """校验并清洗字段定义，返回 (fields, errors)。"""
    if not isinstance(raw_fields, list) or not raw_fields:
        return [], {"fields": "至少要有一个字段"}

    seen = set()
    cleaned = []
    for idx, item in enumerate(raw_fields, start=1):
        if not isinstance(item, dict):
            return [], {"fields": f"第 {idx} 个字段格式不正确"}
        key = (item.get("key") or "").strip()
        label = (item.get("label") or "").strip()
        ftype = item.get("type") or "text"
        if not key:
            return [], {"fields": f"第 {idx} 个字段缺少标识"}
        if not label:
            return [], {"fields": f"第 {idx} 个字段缺少名称"}
        if key in seen:
            return [], {"fields": f"字段标识 {key} 重复"}
        if ftype not in FIELD_TYPE_KEYS:
            return [], {"fields": f"字段 {label} 的类型 {ftype} 不支持"}
        seen.add(key)
        cleaned.append({
            "key": key,
            "label": label,
            "type": ftype,
            "required": bool(item.get("required")),
            "options": item.get("options") or [],
        })
    return cleaned, None


def _normalize_flow(raw_flow):
    if not isinstance(raw_flow, list) or not raw_flow:
        return [{"key": "new", "label": "待处理", "color": "gold"}], None
    if len(raw_flow) > 5:
        return [], {"flow": "状态最多 5 个"}

    seen = set()
    cleaned = []
    for idx, item in enumerate(raw_flow, start=1):
        if not isinstance(item, dict):
            return [], {"flow": f"第 {idx} 个状态格式不正确"}
        key = (item.get("key") or "").strip()
        label = (item.get("label") or "").strip()
        if not key or not label:
            return [], {"flow": f"第 {idx} 个状态缺少标识或名称"}
        if key in seen:
            return [], {"flow": f"状态标识 {key} 重复"}
        seen.add(key)
        cleaned.append({"key": key, "label": label, "color": item.get("color") or "default"})
    return cleaned, None


class RecordSchemaSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    record_count = serializers.IntegerField(source="records.count", read_only=True)
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True, default="")
    statuses = serializers.SerializerMethodField()

    class Meta:
        model = RecordSchema
        fields = [
            "id", "department", "department_name", "name", "icon", "intro",
            "fields", "flow", "default_view", "is_active", "statuses",
            "record_count", "created_by_name", "created_at", "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]

    def get_statuses(self, obj):
        return obj.flow or []

    def validate_fields(self, value):
        cleaned, errors = _normalize_fields(value)
        if errors:
            raise serializers.ValidationError(errors["fields"])
        return cleaned

    def validate_flow(self, value):
        cleaned, errors = _normalize_flow(value)
        if errors:
            raise serializers.ValidationError(errors["flow"])
        return cleaned

    def validate_name(self, value):
        value = (value or "").strip()
        if not value:
            raise serializers.ValidationError("表名不能为空")
        if len(value) > 40:
            raise serializers.ValidationError("表名不超过 40 个字")
        return value


class RecordSerializer(serializers.ModelSerializer):
    schema_name = serializers.CharField(source="schema.name", read_only=True)
    department = serializers.IntegerField(source="schema.department_id", read_only=True)
    title = serializers.CharField(read_only=True)
    created_by_name = serializers.CharField(source="created_by.display_name", read_only=True, default="")
    updated_by_name = serializers.CharField(source="updated_by.display_name", read_only=True, default="")
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = Record
        fields = [
            "id", "schema", "schema_name", "department", "title", "data", "status",
            "status_label", "created_by", "created_by_name", "updated_by",
            "updated_by_name", "created_at", "updated_at",
        ]
        read_only_fields = ["created_by", "updated_by", "created_at", "updated_at"]

    def get_status_label(self, obj):
        for s in obj.schema.flow or []:
            if s["key"] == obj.status:
                return s["label"]
        return obj.status

    def validate(self, attrs):
        schema = attrs.get("schema") or getattr(self.instance, "schema", None)
        if not schema:
            raise serializers.ValidationError({"schema": "必须指定所属表"})
        if self.instance and attrs.get("schema") and attrs["schema"] != self.instance.schema:
            raise serializers.ValidationError({"schema": "记录不能换表"})

        data = attrs.get("data", getattr(self.instance, "data", {}) or {})
        if not isinstance(data, dict):
            raise serializers.ValidationError({"data": "内容格式不正确"})

        fields = schema.field_map()
        cleaned = {}
        errors = {}
        for key, field in fields.items():
            value = data.get(key)
            if value in ("", None, []):
                if field.get("required"):
                    errors[key] = f"{field['label']}必填"
                continue
            ftype = field["type"]
            if ftype == "number":
                try:
                    value = float(value)
                except (TypeError, ValueError):
                    errors[key] = f"{field['label']}必须是数字"
                    continue
            elif ftype == "boolean":
                value = bool(value)
            elif ftype == "member":
                if not User.objects.filter(pk=value).exists():
                    errors[key] = f"{field['label']}指向的社员不存在"
                    continue
            elif ftype in ("select", "multiselect"):
                allowed = {str(o.get("value")) for o in field.get("options") or []}
                if ftype == "select":
                    if allowed and str(value) not in allowed:
                        errors[key] = f"{field['label']}取值不在选项里"
                        continue
                else:
                    if not isinstance(value, list):
                        errors[key] = f"{field['label']}需要多选"
                        continue
                    if allowed and any(str(v) not in allowed for v in value):
                        errors[key] = f"{field['label']}有取值不在选项里"
                        continue
            cleaned[key] = value

        # 不在 schema 里的键一律丢弃，避免脏数据
        attrs["data"] = cleaned
        if errors:
            raise serializers.ValidationError(errors)

        status = attrs.get("status")
        if status and status not in {s["key"] for s in schema.flow}:
            raise serializers.ValidationError({"status": "状态不在该表的流程里"})
        if not status and not self.instance:
            attrs["status"] = schema.initial_status
        return attrs