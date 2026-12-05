"""图片上传与通知能力的补充测试。"""
import base64
import io
import tempfile
from datetime import timedelta

from django.core import mail
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import Department, JoinApplication, User
from content.models import Article
from gear.models import Gear, GearLoan

TEST_MEDIA_ROOT = tempfile.mkdtemp(prefix="fy-test-media-")

# 1x1 透明 PNG
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8AAAwAB/AF+pQAAAABJRU5ErkJggg=="
)


def png_upload(name="cover.png"):
    return SimpleUploadedFile(name, PNG_BYTES, content_type="image/png")


def reset_storage():
    """override_settings(MEDIA_ROOT=...) 后让 default_storage 重新读取配置。"""
    default_storage.__dict__.pop("base_location", None)


@override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
class UploadTests(TestCase):
    def setUp(self):
        reset_storage()
        self.client = APIClient()
        self.dept = Department.objects.create(name="宣传部")
        self.admin = User.objects.create_user(
            username="a1", password="Passw0rd!", real_name="社长",
            role=User.ROLE_ADMIN, student_id="2000000001", department=self.dept,
        )
        self.member = User.objects.create_user(
            username="m1", password="Passw0rd!", real_name="社员",
            role=User.ROLE_MEMBER, student_id="2000000002", department=self.dept,
        )
        self.tmp_media = tempfile.mkdtemp()

    def test_officer_uploads_image_and_gets_path(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(
            "/api/upload/", {"file": png_upload(), "kind": "articles"}, format="multipart"
        )
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        self.assertTrue(body["path"].startswith("articles/"))
        self.assertTrue(body["path"].endswith(".png"))
        self.assertIn("/media/articles/", body["url"])

    def test_member_cannot_upload(self):
        self.client.force_authenticate(self.member)
        r = self.client.post("/api/upload/", {"file": png_upload()}, format="multipart")
        self.assertEqual(r.status_code, 403)

    def test_fake_image_rejected(self):
        self.client.force_authenticate(self.admin)
        fake = SimpleUploadedFile("evil.png", b"<html>not an image</html>", content_type="image/png")
        r = self.client.post("/api/upload/", {"file": fake}, format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertIn("不是有效图片", r.json()["detail"])

    @override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
    def test_article_cover_accepts_uploaded_path(self):
        self.client.force_authenticate(self.admin)
        up = self.client.post(
            "/api/upload/", {"file": png_upload("a.png"), "kind": "articles"}, format="multipart"
        ).json()

        r = self.client.post(
            "/api/articles/",
            {"title": "冬训动员", "category": "notice", "content": "<p>正文</p>",
             "cover": up["path"]},
            format="json",
        )
        self.assertEqual(r.status_code, 201, r.content)
        article = Article.objects.get(title="冬训动员")
        self.assertTrue(article.cover.name.startswith("articles/"))
        self.assertIn("/media/articles/", r.json()["cover_url"])

    @override_settings(MEDIA_ROOT=TEST_MEDIA_ROOT)
    def test_article_cover_rejects_traversal(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post(
            "/api/articles/",
            {"title": "越权", "content": "x", "cover": "../../etc/passwd.png"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)


class NotifyTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.dept = Department.objects.create(name="训练部")
        self.admin = User.objects.create_user(
            username="a2", password="Passw0rd!", real_name="社长",
            role=User.ROLE_ADMIN, student_id="3000000001", department=self.dept,
        )
        self.member = User.objects.create_user(
            username="m2", password="Passw0rd!", real_name="李四",
            role=User.ROLE_MEMBER, student_id="3000000002",
            email="lisi@cau.edu.cn", department=self.dept,
        )

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_approve_sends_account_mail(self):
        app = JoinApplication.objects.create(
            name="王五", student_id="3000000003", phone="13800000000",
            email="wangwu@cau.edu.cn", department_pref=self.dept,
        )
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"/api/applications/{app.id}/approve/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("wangwu@cau.edu.cn", mail.outbox[0].to)
        self.assertIn(r.json()["initial_password"], mail.outbox[0].body)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_check_overdue_marks_and_mails(self):
        gear = Gear.objects.create(
            name="双人帐", category="tent", quantity_total=4, quantity_available=2
        )
        loan = GearLoan.objects.create(
            gear=gear, user=self.member, quantity=2,
            borrow_date=timezone.localdate() - timedelta(days=10),
            due_date=timezone.localdate() - timedelta(days=3),
        )
        call_command("check_overdue", verbosity=0)

        loan.refresh_from_db()
        self.assertEqual(loan.status, "overdue")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("lisi@cau.edu.cn", mail.outbox[0].to)
        self.assertIn("双人帐", mail.outbox[0].body)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_check_overdue_dry_run_does_not_touch(self):
        gear = Gear.objects.create(name="登山杖", category="pole", quantity_total=2,
                                   quantity_available=1)
        loan = GearLoan.objects.create(
            gear=gear, user=self.member,
            borrow_date=timezone.localdate() - timedelta(days=5),
            due_date=timezone.localdate() - timedelta(days=1),
        )
        out = io.StringIO()
        call_command("check_overdue", "--dry-run", stdout=out)
        loan.refresh_from_db()
        self.assertEqual(loan.status, "borrowed")
        self.assertEqual(len(mail.outbox), 0)
        self.assertIn("dry-run", out.getvalue())