from rest_framework import serializers

from .uploads import UploadError, clean_media_path, media_url


class MediaPathField(serializers.ImageField):
    """图片字段：既能接收上传的文件，也能接收 /api/upload/ 返回的相对路径。

    读出时统一给相对路径（``articles/202612/ab12.jpg``），前端自行拼 ``/media/``；
    列表页展示用各 Serializer 里的 ``*_url`` 绝对地址。
    """

    def to_internal_value(self, data):
        if isinstance(data, str):
            try:
                return clean_media_path(data)
            except UploadError as exc:
                raise serializers.ValidationError(str(exc))
        if data in (None, ""):
            return None
        return super().to_internal_value(data)

    def to_representation(self, value):
        if not value:
            return ""
        return getattr(value, "name", "") or ""


class MediaUrlMixin:
    """给 Serializer 用：把 ImageField 转成可直接 <img src> 的绝对地址。"""

    media_field = "cover"

    def media_url(self, obj):
        return media_url(getattr(obj, self.media_field, None), self.context.get("request"))