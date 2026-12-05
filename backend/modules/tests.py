"""模块化层回归测试：装模块的权限、自建表的校验、记录的状态流转与导出。"""
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Department, User

from .models import DepartmentModule, Record, RecordSchema

FIELDS = [
    {"key": "sponsor", "label": "赞助商", "type": "text", "required": True, "options": []},
    {"key": "amount", "label": "金额", "type": "number", "required": False, "options": []},
    {"key": "stage", "label": "阶段", "type": "select", "required": False, "options": [
        {"value": "contact", "label": "接触"},
        {"value": "signed", "label": "已签约"},
    ]},
]
FLOW = [
    {"key": "contact", "label": "接触", "color": "default"},
    {"key": "signed", "label": "已签约", "color": "green"},
]


class ModuleBase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.outreach = Department.objects.create(name="外联部")
        self.gear_dept = Department.objects.create(name="装备部")
        self.admin = User.objects.create_user(
            username="admin1", password="Passw0rd!", real_name="社长",
            role=User.ROLE_ADMIN, student_id="5000000001",
        )
        self.leader = User.objects.create_user(
            username="leader1", password="Passw0rd!", real_name="外联部长",
            role=User.ROLE_OFFICER, student_id="5000000002", department=self.outreach,
        )
        self.member = User.objects.create_user(
            username="member1", password="Passw0rd!", real_name="外联干事",
            role=User.ROLE_MEMBER, student_id="5000000003", department=self.outreach,
        )
        self.other = User.objects.create_user(
            username="other1", password="Passw0rd!", real_name="装备部的人",
            role=User.ROLE_OFFICER, student_id="5000000004", department=self.gear_dept,
        )

    def auth(self, user):
        self.client.force_authenticate(user=user)


class CatalogTests(ModuleBase):
    def test_catalog_requires_login(self):
        self.assertEqual(self.client.get("/api/module-catalog/").status_code, 401)

    def test_catalog_lists_modules(self):
        self.auth(self.member)
        resp = self.client.get("/api/module-catalog/")
        self.assertEqual(resp.status_code, 200)
        keys = {m["key"] for m in resp.data["modules"]}
        self.assertIn("gear", keys)
        self.assertIn("content", keys)
        self.assertTrue(resp.data["field_types"])


class DeptModuleTests(ModuleBase):
    def test_only_dept_manager_can_install(self):
        self.auth(self.member)
        resp = self.client.post("/api/dept-modules/", {
            "department": self.outreach.id, "module_key": "content",
        })
        self.assertEqual(resp.status_code, 403)

    def test_dept_leader_installs_module(self):
        self.auth(self.leader)
        resp = self.client.post("/api/dept-modules/", {
            "department": self.outreach.id, "module_key": "content",
            "visible_to": "dept",
        })
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(resp.data["module_name"], "内容与社庆")

    def test_cannot_install_module_for_other_department(self):
        self.auth(self.other)
        resp = self.client.post("/api/dept-modules/", {
            "department": self.outreach.id, "module_key": "content",
        })
        self.assertEqual(resp.status_code, 403)

    def test_duplicate_install_rejected(self):
        DepartmentModule.objects.create(department=self.outreach, module_key="content")
        self.auth(self.admin)
        resp = self.client.post("/api/dept-modules/", {
            "department": self.outreach.id, "module_key": "content",
        })
        self.assertEqual(resp.status_code, 400)


class SchemaTests(ModuleBase):
    def test_member_cannot_create_schema(self):
        self.auth(self.member)
        resp = self.client.post("/api/record-schemas/", {
            "department": self.outreach.id, "name": "赞助表", "fields": FIELDS, "flow": FLOW,
        })
        self.assertEqual(resp.status_code, 403)

    def test_leader_creates_schema_and_statuses_normalized(self):
        self.auth(self.leader)
        resp = self.client.post("/api/record-schemas/", {
            "department": self.outreach.id, "name": "赞助表", "fields": FIELDS, "flow": FLOW,
        }, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(resp.data["flow"][0]["key"], "contact")

    def test_bad_field_type_rejected(self):
        self.auth(self.leader)
        bad = [{"key": "x", "label": "X", "type": "formula"}]
        resp = self.client.post("/api/record-schemas/", {
            "department": self.outreach.id, "name": "怪表", "fields": bad,
        })
        self.assertEqual(resp.status_code, 400)

    def test_flow_capped_at_five(self):
        self.auth(self.leader)
        flow = [{"key": f"s{i}", "label": f"状态{i}"} for i in range(6)]
        resp = self.client.post("/api/record-schemas/", {
            "department": self.outreach.id, "name": "长表", "fields": FIELDS, "flow": flow,
        })
        self.assertEqual(resp.status_code, 400)

    def test_templates_available(self):
        self.auth(self.leader)
        resp = self.client.get("/api/record-schemas/templates/")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(any(t["name"] == "赞助跟进表" for t in resp.data))


class RecordTests(ModuleBase):
    def setUp(self):
        super().setUp()
        self.schema = RecordSchema.objects.create(
            department=self.outreach, name="赞助表", fields=FIELDS, flow=FLOW,
            created_by=self.leader,
        )

    def test_create_record_with_default_status(self):
        self.auth(self.member)
        resp = self.client.post("/api/records/", {
            "schema": self.schema.id,
            "data": {"sponsor": "西山户外", "amount": "3000", "stage": "contact"},
        }, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertEqual(resp.data["status"], "contact")
        self.assertEqual(resp.data["data"]["amount"], 3000.0)

    def test_required_field_enforced(self):
        self.auth(self.member)
        resp = self.client.post("/api/records/", {"schema": self.schema.id, "data": {}},
                                format="json")
        self.assertEqual(resp.status_code, 400)

    def test_unknown_keys_dropped(self):
        self.auth(self.member)
        resp = self.client.post("/api/records/", {
            "schema": self.schema.id,
            "data": {"sponsor": "某公司", "hack": "drop me"},
        }, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        self.assertNotIn("hack", resp.data["data"])

    def test_other_department_cannot_see_records(self):
        self.auth(self.other)
        resp = self.client.get(f"/api/records/?schema={self.schema.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["count"], 0)

    def test_transition_updates_status(self):
        record = Record.objects.create(
            schema=self.schema, data={"sponsor": "某公司"}, created_by=self.member
        )
        self.auth(self.member)
        resp = self.client.post(f"/api/records/{record.id}/transition/", {"status": "signed"})
        self.assertEqual(resp.status_code, 200, resp.data)
        record.refresh_from_db()
        self.assertEqual(record.status, "signed")

    def test_transition_rejects_unknown_status(self):
        record = Record.objects.create(
            schema=self.schema, data={"sponsor": "某公司"}, created_by=self.member
        )
        self.auth(self.member)
        resp = self.client.post(f"/api/records/{record.id}/transition/", {"status": "lost"})
        self.assertEqual(resp.status_code, 400)

    def test_export_returns_xlsx(self):
        Record.objects.create(schema=self.schema, data={"sponsor": "某公司"}, created_by=self.member)
        self.auth(self.leader)
        resp = self.client.get(f"/api/records/export/?schema={self.schema.id}")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("spreadsheet", resp["Content-Type"])


class WorkbenchTests(ModuleBase):
    def test_member_sees_own_department_modules(self):
        DepartmentModule.objects.create(
            department=self.outreach, module_key="content", visible_to="dept"
        )
        self.auth(self.member)
        resp = self.client.get("/api/workbench/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["departments"]), 1)
        dept = resp.data["departments"][0]
        self.assertEqual(dept["name"], "外联部")
        self.assertEqual(dept["modules"][0]["key"], "content")
        self.assertFalse(dept["is_manager"])

    def test_admin_sees_all_departments(self):
        self.auth(self.admin)
        resp = self.client.get("/api/workbench/")
        self.assertEqual(len(resp.data["departments"]), 2)

    def test_todos_include_pending_records(self):
        schema = RecordSchema.objects.create(
            department=self.outreach, name="赞助表", fields=FIELDS, flow=FLOW
        )
        Record.objects.create(schema=schema, data={"sponsor": "A"}, created_by=self.member)
        self.auth(self.leader)
        resp = self.client.get("/api/workbench/")
        titles = [t["title"] for t in resp.data["todos"]]
        self.assertTrue(any("赞助表" in t for t in titles))