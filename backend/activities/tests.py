from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from activities.models import Activity, Registration


class SignupFlowTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username="a", password="Passw0rd!", role=User.ROLE_ADMIN, student_id="1"
        )
        self.u1 = User.objects.create_user(
            username="u1", password="Passw0rd!", real_name="甲", role=User.ROLE_MEMBER, student_id="2"
        )
        self.u2 = User.objects.create_user(
            username="u2", password="Passw0rd!", real_name="乙", role=User.ROLE_MEMBER, student_id="3"
        )
        self.activity = Activity.objects.create(
            title="测试徒步", category="hiking",
            start_time=timezone.now() + timedelta(days=5),
            end_time=timezone.now() + timedelta(days=5, hours=6),
            capacity=1, status="published", need_waiver=True,
            signup_deadline=timezone.now() + timedelta(days=4),
            points_reward=5, created_by=self.admin,
        )

    def test_signup_requires_waiver(self):
        self.client.force_authenticate(self.u1)
        r = self.client.post(f"/api/activities/{self.activity.id}/signup/",
                             {"waiver_signed": False}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_second_signup_goes_to_waitlist(self):
        self.client.force_authenticate(self.u1)
        r1 = self.client.post(f"/api/activities/{self.activity.id}/signup/",
                              {"waiver_signed": True}, format="json")
        self.assertEqual(r1.json()["registration"]["status"], "approved")

        self.client.force_authenticate(self.u2)
        r2 = self.client.post(f"/api/activities/{self.activity.id}/signup/",
                              {"waiver_signed": True}, format="json")
        self.assertEqual(r2.json()["registration"]["status"], "waitlist")

    def test_cancel_promotes_waitlist(self):
        self.client.force_authenticate(self.u1)
        self.client.post(f"/api/activities/{self.activity.id}/signup/",
                         {"waiver_signed": True}, format="json")
        self.client.force_authenticate(self.u2)
        self.client.post(f"/api/activities/{self.activity.id}/signup/",
                         {"waiver_signed": True}, format="json")

        self.client.force_authenticate(self.u1)
        self.client.post(f"/api/activities/{self.activity.id}/cancel-signup/")

        reg = Registration.objects.get(activity=self.activity, user=self.u2)
        self.assertEqual(reg.status, "approved")

    def test_duplicate_signup_rejected(self):
        self.client.force_authenticate(self.u1)
        self.client.post(f"/api/activities/{self.activity.id}/signup/",
                         {"waiver_signed": True}, format="json")
        r = self.client.post(f"/api/activities/{self.activity.id}/signup/",
                             {"waiver_signed": True}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_checkin_adds_points(self):
        reg = Registration.objects.create(
            activity=self.activity, user=self.u1, status="approved", waiver_signed=True
        )
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"/api/activities/{self.activity.id}/checkin/{reg.id}/")
        self.assertEqual(r.status_code, 200)
        self.u1.refresh_from_db()
        self.assertEqual(self.u1.points, 5)

    def test_normal_member_cannot_checkin(self):
        reg = Registration.objects.create(
            activity=self.activity, user=self.u1, status="approved", waiver_signed=True
        )
        self.client.force_authenticate(self.u2)
        r = self.client.post(f"/api/activities/{self.activity.id}/checkin/{reg.id}/")
        self.assertEqual(r.status_code, 403)


class ExportTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username="ad", password="Passw0rd!", role=User.ROLE_ADMIN, student_id="9"
        )

    def test_members_export_returns_xlsx(self):
        self.client.force_authenticate(self.admin)
        r = self.client.get("/api/members/export/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("spreadsheetml", r["Content-Type"])
        self.assertGreater(len(r.content), 1000)