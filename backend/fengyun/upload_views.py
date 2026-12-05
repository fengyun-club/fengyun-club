from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsOfficerOrAbove
from .uploads import UploadError, save_image


class ImageUploadView(APIView):
    """后台统一的图片上传入口：返回相对路径，交给业务接口保存。"""

    permission_classes = [IsOfficerOrAbove]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get("file")
        if not upload:
            return Response({"detail": "未选择文件"}, status=status.HTTP_400_BAD_REQUEST)

        kind = request.data.get("kind") or "misc"
        try:
            data = save_image(upload, kind=str(kind))
        except UploadError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        data["url"] = request.build_absolute_uri(data["url"])
        return Response(data, status=status.HTTP_201_CREATED)