"""端到端冒烟测试：python manage.py shell < scripts/smoke_test.py"""
import json

from django.core.cache import cache
from django.test import Client

c = Client()

# 1) 验证码
r = c.get("/api/auth/captcha/")
assert r.status_code == 200, r.content
key = r.json()["key"]
code = cache.get(f"captcha:{key}")

# 2) 登录
r = c.post(
    "/api/auth/login/",
    data=json.dumps({
        "username": "admin",
        "password": "Fengyun@2026",
        "captcha_key": key,
        "captcha_code": code,
    }),
    content_type="application/json",
)
print("登录:", r.status_code, list(r.json().keys()))
token = r.json()["access"]
auth = {"HTTP_AUTHORIZATION": f"Bearer {token}"}

# 3) 权限：未登录访问社员列表应 401
r = c.get("/api/members/")
print("未登录访问社员列表:", r.status_code)

# 4) 社员列表与统计
r = c.get("/api/members/?page_size=2", **auth)
print("社员列表:", r.status_code, "count=", r.json().get("count"))
r = c.get("/api/members/summary/", **auth)
print("社员统计:", r.status_code, r.json())

# 5) Excel 导出
r = c.get("/api/members/export/", **auth)
print("社员导出:", r.status_code, r["Content-Type"], len(r.content), "bytes")

# 6) 活动报名（用普通社员账号）
c2 = Client()
r = c2.get("/api/auth/captcha/")
k2 = r.json()["key"]
code2 = cache.get(f"captcha:{k2}")
r = c2.post("/api/auth/login/", data=json.dumps({
    "username": "member02", "password": "Fengyun@2026",
    "captcha_key": k2, "captcha_code": code2}), content_type="application/json")
tok2 = r.json()["access"]
auth2 = {"HTTP_AUTHORIZATION": f"Bearer {tok2}"}

acts = c.get("/api/activities/?status=published", **auth2).json()["results"]
target = next(a for a in acts if a["title"].startswith("2026 冬季"))
r = c2.post(f"/api/activities/{target['id']}/signup/", data=json.dumps({
    "waiver_signed": True, "emergency_contact": "父亲", "emergency_phone": "13800000000"
}), content_type="application/json", **auth2)
print("报名:", r.status_code, r.json().get("detail"))

# 7) 干事才有权限的装备借出
r = c2.post("/api/gear-loans/borrow/", data=json.dumps({
    "gear": 1, "quantity": 1, "due_date": "2026-12-20"}), content_type="application/json", **auth2)
print("普通社员借装备(应403):", r.status_code)

r = c.post("/api/gear-loans/borrow/", data=json.dumps({
    "gear": 1, "quantity": 2, "due_date": "2026-12-20"}), content_type="application/json", **auth)
print("管理员借装备:", r.status_code, r.json().get("gear_name"), r.json().get("quantity"))

print("SMOKE TEST DONE")