from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from gear.models import Gear


class GearLoanTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username="ga", password="Passw0rd!", role=User.ROLE_ADMIN, student_id="1"
        )
        self.member = User.objects.create_user(
            username="gm", password="Passw0rd!", role=User.ROLE_MEMBER, student_id="2"
        )
        self.gear = Gear.objects.create(
            name="帐篷", category="tent", quantity_total=3, quantity_available=3
        )

    def _borrow(self, qty=1):
        return self.client.post("/api/gear-loans/borrow/", {
            "gear": self.gear.id,
            "quantity": qty,
            "due_date": (timezone.localdate() + timedelta(days=7)).isoformat(),
        }, format="json")

    def test_borrow_reduces_available(self):
        self.client.force_authenticate(self.admin)
        r = self._borrow(2)
        self.assertEqual(r.status_code, 201)
        self.gear.refresh_from_db()
        self.assertEqual(self.gear.quantity_available, 1)

    def test_over_borrow_rejected(self):
        self.client.force_authenticate(self.admin)
        r = self._borrow(5)
        self.assertEqual(r.status_code, 400)
        self.gear.refresh_from_db()
        self.assertEqual(self.gear.quantity_available, 3)

    def test_member_cannot_borrow(self):
        self.client.force_authenticate(self.member)
        self.assertEqual(self._borrow(1).status_code, 403)

    def test_return_restores_available(self):
        self.client.force_authenticate(self.admin)
        loan_id = self._borrow(2).json()["id"]
        r = self.client.post(f"/api/gear-loans/{loan_id}/give_back/", {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.gear.refresh_from_db()
        self.assertEqual(self.gear.quantity_available, 3)

    def test_damaged_return_keeps_stock_reduced(self):
        self.client.force_authenticate(self.admin)
        loan_id = self._borrow(1).json()["id"]
        self.client.post(f"/api/gear-loans/{loan_id}/give_back/",
                         {"damaged": True, "damage_note": "支架断裂"}, format="json")
        self.gear.refresh_from_db()
        self.assertEqual(self.gear.quantity_total, 2)
        self.assertEqual(self.gear.quantity_available, 2)