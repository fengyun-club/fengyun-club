from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Department, JoinApplication, User


class AuthTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.dept = Department.objects.create(name="训练部")
        self.admin = User.objects.create_user(
            username="admin1", password="Passw0rd!", real_name="社长",
            role=User.ROLE_ADMIN, student_id="1000000001", department=self.dept,
        )
        self.member = User.objects.create_user(
            username="m1", password="Passw0rd!", real_name="社员",
            role=User.ROLE_MEMBER, student_id="1000000002", department=self.dept,
        )

    def _captcha(self):
        r = self.client.get("/api/auth/captcha/")
        self.assertEqual(r.status_code, 200)
        key = r.json()["key"]
        return key, cache.get(f"captcha:{key}")

    def test_captcha_returns_image(self):
        r = self.client.get("/api/auth/captcha/")
        self.assertTrue(r.json()["image"].startswith("data:image/png;base64,"))

    def test_login_with_wrong_captcha_rejected(self):
        key, _ = self._captcha()
        r = self.client.post("/api/auth/login/", {
            "username": "admin1", "password": "Passw0rd!",
            "captcha_key": key, "captcha_code": "XXXX",
        }, format="json")
        self.assertEqual(r.status_code, 400)

    def test_login_success_returns_tokens(self):
        key, code = self._captcha()
        r = self.client.post("/api/auth/login/", {
            "username": "admin1", "password": "Passw0rd!",
            "captcha_key": key, "captcha_code": code,
        }, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.json())
        self.assertEqual(r.json()["user"]["role"], "admin")

    def test_login_with_wrong_password(self):
        key, code = self._captcha()
        r = self.client.post("/api/auth/login/", {
            "username": "admin1", "password": "wrong",
            "captcha_key": key, "captcha_code": code,
        }, format="json")
        self.assertEqual(r.status_code, 400)

    def test_member_cannot_list_members(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self.client.get("/api/members/").status_code, 403)

    def test_admin_can_list_members(self):
        self.client.force_authenticate(self.admin)
        r = self.client.get("/api/members/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 2)

    def test_member_cannot_create_member(self):
        self.client.force_authenticate(self.member)
        r = self.client.post("/api/members/", {
            "username": "hack", "password": "123456",
        }, format="json")
        self.assertEqual(r.status_code, 403)


class JoinApplicationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.dept = Department.objects.create(name="外联部")
        self.admin = User.objects.create_user(
            username="admin2", password="Passw0rd!", role=User.ROLE_ADMIN,
            student_id="2000000001",
        )

    def test_public_can_apply(self):
        r = self.client.post("/api/applications/", {
            "name": "周新", "student_id": "2025010009", "phone": "13900000009",
            "department_pref": self.dept.id,
        }, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(JoinApplication.objects.count(), 1)

    def test_duplicate_pending_application_rejected(self):
        payload = {"name": "周新", "student_id": "2025010009", "phone": "13900000009"}
        self.client.post("/api/applications/", payload, format="json")
        r = self.client.post("/api/applications/", payload, format="json")
        self.assertEqual(r.status_code, 400)

    def test_approve_creates_account(self):
        app = JoinApplication.objects.create(
            name="周新", student_id="2025010009", phone="13900000009",
            department_pref=self.dept,
        )
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"/api/applications/{app.id}/approve/", {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(User.objects.filter(username="2025010009").exists())
        app.refresh_from_db()
        self.assertEqual(app.status, JoinApplication.STATUS_APPROVED)