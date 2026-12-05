"""图形验证码：生成 PNG（base64 内联）并用缓存校验。"""
import base64
import io
import random
import uuid

from django.core.cache import cache
from PIL import Image, ImageDraw, ImageFont

CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CACHE_PREFIX = "captcha:"
TTL = 300


def _font(size=26):
    for path in (
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate_captcha():
    code = "".join(random.choices(CHARS, k=4))
    key = uuid.uuid4().hex
    cache.set(f"{CACHE_PREFIX}{key}", code.upper(), TTL)

    width, height = 120, 40
    img = Image.new("RGB", (width, height), (247, 250, 247))
    draw = ImageDraw.Draw(img)

    for _ in range(6):
        draw.line(
            [(random.randint(0, width), random.randint(0, height)),
             (random.randint(0, width), random.randint(0, height))],
            fill=(random.randint(150, 210), random.randint(170, 215), random.randint(160, 205)),
            width=1,
        )
    for _ in range(80):
        draw.point(
            (random.randint(0, width), random.randint(0, height)),
            fill=(random.randint(120, 200), random.randint(150, 200), random.randint(130, 190)),
        )

    font = _font(26)
    for i, ch in enumerate(code):
        draw.text(
            (10 + i * 26, random.randint(2, 8)),
            ch,
            font=font,
            fill=(random.randint(0, 40), random.randint(105, 150), random.randint(50, 90)),
        )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    encoded = base64.b64encode(buf.getvalue()).decode()
    return key, f"data:image/png;base64,{encoded}"


def verify_captcha(key, code):
    if not key or not code:
        return False
    cache_key = f"{CACHE_PREFIX}{key}"
    expected = cache.get(cache_key)
    if not expected:
        return False
    cache.delete(cache_key)
    return expected == str(code).strip().upper()