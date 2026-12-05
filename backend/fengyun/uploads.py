"""统一的图片上传落盘与路径校验。

后台表单里的图片（文章封面、活动封面、装备照片、相册照片）先走
``POST /api/upload/`` 落到 MEDIA_ROOT，再把返回的相对路径提交给业务接口，
避免每个 ModelViewSet 都自己处理 multipart。
"""
import os
import uuid
from pathlib import Path

from django.conf import settings
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import UploadedFile

MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_KINDS = {"articles", "activities", "albums", "gear", "avatars", "misc"}


class UploadError(ValueError):
    """上传内容不合规，视图层直接转成 400。"""


def _sniff_is_image(upload: UploadedFile) -> bool:
    """用文件头判断真实类型，不信任 content-type。"""
    head = upload.read(16)
    upload.seek(0)
    if head.startswith(b"\xff\xd8\xff"):          # JPEG
        return True
    if head.startswith(b"\x89PNG\r\n\x1a\n"):     # PNG
        return True
    if head[:6] in (b"GIF87a", b"GIF89a"):        # GIF
        return True
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":  # WebP
        return True
    return False


def save_image(upload: UploadedFile, kind: str = "misc") -> dict:
    if kind not in ALLOWED_KINDS:
        kind = "misc"
    ext = Path(upload.name or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise UploadError("仅支持 jpg / png / webp / gif 格式的图片")
    if upload.size > MAX_IMAGE_BYTES:
        raise UploadError("图片不能超过 10MB")
    if not _sniff_is_image(upload):
        raise UploadError("文件内容不是有效图片")

    from django.utils import timezone

    sub = f"{kind}/{timezone.localtime():%Y%m}"
    name = f"{uuid.uuid4().hex[:16]}{ext}"
    rel_path = f"{sub}/{name}"

    target = Path(settings.MEDIA_ROOT) / sub
    target.mkdir(parents=True, exist_ok=True)
    saved = default_storage.save(rel_path, upload)

    return {
        "path": saved,
        "url": f"{settings.MEDIA_URL.rstrip('/')}/{saved}",
        "size": upload.size,
    }


def clean_media_path(value: str) -> str:
    """校验前端回传的相对路径，防止越权写入 MEDIA_ROOT 之外。"""
    raw = (value or "").strip()
    if not raw:
        return ""
    if raw.startswith(settings.MEDIA_URL):
        raw = raw[len(settings.MEDIA_URL):]
    raw = raw.lstrip("/")
    if ".." in raw or raw.startswith("."):
        raise UploadError("图片路径不合法")
    if not raw.lower().endswith(tuple(ALLOWED_EXT)):
        raise UploadError("图片路径不合法")

    root = Path(settings.MEDIA_ROOT).resolve()
    target = (root / raw).resolve()
    if root not in target.parents and target != root:
        raise UploadError("图片路径不合法")
    if not target.exists():
        raise UploadError("图片不存在，请重新上传")
    return raw


def media_url(field_file, request=None) -> str:
    if not field_file:
        return ""
    try:
        url = field_file.url
    except ValueError:
        return ""
    if request is not None:
        return request.build_absolute_uri(url)
    return url


def delete_media(path: str) -> None:
    if not path:
        return
    try:
        if os.path.exists(Path(settings.MEDIA_ROOT) / path):
            default_storage.delete(path)
    except OSError:
        pass