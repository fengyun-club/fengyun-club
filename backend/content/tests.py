"""相册接口回归测试：photo_count 曾被同名 property 覆盖导致 500。"""
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from content.models import Album, Photo


class AlbumApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create_user(
            username="albumadmin", password="Passw0rd!", real_name="社长",
            role=User.ROLE_ADMIN, student_id="5000000001",
        )
        self.album = Album.objects.create(title="海坨山秋色", is_published=True)
        Photo.objects.create(album=self.album, image="albums/202610/a.jpg", caption="日出")
        Photo.objects.create(album=self.album, image="albums/202610/b.jpg", caption="营地")

    def test_album_list_returns_photo_count(self):
        r = self.client.get("/api/albums/")
        self.assertEqual(r.status_code, 200, r.content)
        row = r.json()["results"][0]
        self.assertEqual(row["title"], "海坨山秋色")
        self.assertEqual(row["photo_count"], 2)
        self.assertIn("/media/albums/", row["cover_url"])

    def test_album_detail_returns_photo_count(self):
        self.client.force_authenticate(self.admin)
        r = self.client.get(f"/api/albums/{self.album.id}/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["photo_count"], 2)
        self.assertEqual(len(r.json()["photos"]), 2)