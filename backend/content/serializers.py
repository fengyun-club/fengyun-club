from rest_framework import serializers

from fengyun.fields import MediaPathField
from fengyun.uploads import media_url

from .models import Album, Article, Blessing, Photo


class ArticleListSerializer(serializers.ModelSerializer):
    cover = MediaPathField(required=False, allow_null=True)
    cover_url = serializers.SerializerMethodField()
    category_display = serializers.CharField(source="get_category_display", read_only=True)

    class Meta:
        model = Article
        fields = ["id", "title", "category", "category_display", "cover", "cover_url",
                  "summary", "author_name", "is_pinned", "views", "published_at", "created_at"]

    def get_cover_url(self, obj):
        return media_url(obj.cover, self.context.get("request"))


class ArticleDetailSerializer(ArticleListSerializer):
    class Meta(ArticleListSerializer.Meta):
        fields = ArticleListSerializer.Meta.fields + ["content"]


class PhotoSerializer(serializers.ModelSerializer):
    image = MediaPathField(required=False)
    url = serializers.SerializerMethodField()

    class Meta:
        model = Photo
        fields = ["id", "image", "url", "caption", "order"]

    def get_url(self, obj):
        return media_url(obj.image, self.context.get("request"))


class AlbumListSerializer(serializers.ModelSerializer):
    cover = MediaPathField(required=False, allow_null=True)
    cover_url = serializers.SerializerMethodField()
    photo_count = serializers.SerializerMethodField()
    activity_title = serializers.CharField(source="activity.title", read_only=True, default="")

    class Meta:
        model = Album
        fields = ["id", "title", "cover", "cover_url", "taken_on", "intro",
                  "photo_count", "activity_title", "is_published"]

    def get_cover_url(self, obj):
        if obj.cover:
            return media_url(obj.cover, self.context.get("request"))
        first = obj.photos.first()
        if first:
            return media_url(first.image, self.context.get("request"))
        return ""

    def get_photo_count(self, obj):
        # 列表页用 annotate 的 photo_total 避免 N+1；详情页回退到 property
        total = getattr(obj, "photo_total", None)
        return total if total is not None else obj.photos.count()


class AlbumDetailSerializer(AlbumListSerializer):
    photos = PhotoSerializer(many=True, read_only=True)

    class Meta(AlbumListSerializer.Meta):
        fields = AlbumListSerializer.Meta.fields + ["photos"]


class BlessingSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = Blessing
        fields = "__all__"
        read_only_fields = ["status"]

    def validate(self, attrs):
        if not attrs.get("content") and not attrs.get("video_url"):
            raise serializers.ValidationError("请填写祝福语或视频链接")
        return attrs