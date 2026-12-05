"""边界与幂等性回归测试：重复归还、重复签到、超容量审核、申请限流。"""
from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Department, User
from activities.models import Activity, Registration
from gear.models import Gear, GearLoan


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class GuardTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.dept = Department.objects.create(name="训练部")
        self.admin = User.objects.create_user(
            username="ga", password="Passw0rd!", real_name="社长",
            role=User.ROLE_ADMIN, student_id="4000000001", department=self.dept,
        )
        self.member = User.objects.create_user(
            username="gm", password="Passw0rd!", real_name="社员甲",
            role=User.ROLE_MEMBER, student_id="4000000002", department=self.dept,
        )
        self.member2 = User.objects.create_user(
            username="gm2", password="Passw0rd!", real_name="社员乙",
            role=User.ROLE_MEMBER, student_id="4000000003", department=self.dept,
        )
        self.activity = Activity.objects.create(
            title="香山夜爬", category="hiking", capacity=1,
            start_time=timezone.now() + timedelta(days=3), status="published",
            points_reward=8,
        )

    # ---------- 装备归还幂等 ----------
    def test_give_back_twice_is_rejected(self):
        gear = Gear.objects.create(name="头盔", category="helmet",
                                   quantity_total=3, quantity_available=2)
        loan = GearLoan.objects.create(
            gear=gear, user=self.member, quantity=1,
            borrow_date=timezone.localdate(), due_date=timezone.localdate() + timedelta(days=2),
        )
        self.client.force_authenticate(self.admin)
        first = self.client.post(f"/api/gear-loans/{loan.id}/give_back/", {}, format="json")
        self.assertEqual(first.status_code, 200)
        second = self.client.post(f"/api/gear-loans/{loan.id}/give_back/", {}, format="json")
        self.assertEqual(second.status_code, 400)

        gear.refresh_from_db()
        self.assertEqual(gear.quantity_available, 3)  # 只回补一次

    def test_damaged_loan_cannot_be_returned_again(self):
        gear = Gear.objects.create(name="帐篷", category="tent",
                                   quantity_total=5, quantity_available=4)
        loan = GearLoan.objects.create(
            gear=gear, user=self.member, quantity=1,
            borrow_date=timezone.localdate(), due_date=timezone.localdate() + timedelta(days=1),
        )
        self.client.force_authenticate(self.admin)
        self.client.post(f"/api/gear-loans/{loan.id}/give_back/",
                         {"damaged": True}, format="json")
        second = self.client.post(f"/api/gear-loans/{loan.id}/give_back/", {}, format="json")
        self.assertEqual(second.status_code, 400)

        gear.refresh_from_db()
        self.assertEqual(gear.quantity_total, 4)  # 没有被二次扣减

    def test_borrow_with_missing_activity_rejected(self):
        gear = Gear.objects.create(name="冰爪", category="crampon",
                                   quantity_total=2, quantity_available=2)
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/gear-loans/borrow/", {
            "gear": gear.id, "quantity": 1, "activity": 99999,
            "due_date": (timezone.localdate() + timedelta(days=3)).isoformat(),
        }, format="json")
        self.assertEqual(r.status_code, 400)
        gear.refresh_from_db()
        self.assertEqual(gear.quantity_available, 2)  # 库存未被误扣

    # ---------- 签到幂等 ----------
    def test_checkin_twice_adds_points_once(self):
        reg = Registration.objects.create(
            activity=self.activity, user=self.member, status="approved"
        )
        self.client.force_authenticate(self.admin)
        first = self.client.post(
            f"/api/activities/{self.activity.id}/checkin/{reg.id}/", {}, format="json"
        )
        self.assertEqual(first.status_code, 200)
        second = self.client.post(
            f"/api/activities/{self.activity.id}/checkin/{reg.id}/", {}, format="json"
        )
        self.assertEqual(second.status_code, 200)  # 幂等提示，不报错

        self.member.refresh_from_db()
        self.assertEqual(self.member.points, 8)

    # ---------- 审核容量 ----------
    def test_review_approved_beyond_capacity_goes_waitlist(self):
        Registration.objects.create(
            activity=self.activity, user=self.member, status="approved"
        )
        pending = Registration.objects.create(
            activity=self.activity, user=self.member2, status="pending"
        )
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"/api/registrations/{pending.id}/review/",
                             {"status": "approved"}, format="json")
        self.assertEqual(r.status_code, 200)
        pending.refresh_from_db()
        self.assertEqual(pending.status, "waitlist")

    # ---------- 入社申请限流 ----------
    @override_settings(JOIN_RATE_LIMIT=2)
    def test_join_application_rate_limited(self):
        payload = {
            "name": "张三", "student_id": "4000000009", "phone": "13800000000",
            "college": "农学院",
        }
        codes = []
        for i in range(3):
            body = dict(payload, student_id=f"40000000{i}9", name=f"申请人{i}")
            codes.append(self.client.post("/api/applications/", body, format="json").status_code)
        self.assertEqual(codes[:2], [201, 201])
        self.assertEqual(codes[2], 429)