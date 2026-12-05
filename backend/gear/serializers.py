from rest_framework import serializers

from fengyun.fields import MediaPathField
from fengyun.uploads import media_url

from .models import Gear, GearLoan


class GearSerializer(serializers.ModelSerializer):
    image = MediaPathField(required=False, allow_null=True)
    category_display = serializers.CharField(source="get_category_display", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    borrowed_count = serializers.IntegerField(read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Gear
        fields = "__all__"

    def get_image_url(self, obj):
        return media_url(obj.image, self.context.get("request"))


class GearLoanSerializer(serializers.ModelSerializer):
    gear_name = serializers.CharField(source="gear.name", read_only=True)
    gear_category = serializers.CharField(
        source="gear.get_category_display", read_only=True, default=""
    )
    user_name = serializers.CharField(source="user.display_name", read_only=True)
    student_id = serializers.CharField(source="user.student_id", read_only=True, default="")
    activity_title = serializers.CharField(source="activity.title", read_only=True, default="")
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = GearLoan
        fields = "__all__"
        read_only_fields = ["operator", "return_date", "status"]


class GearBorrowSerializer(serializers.Serializer):
    gear = serializers.IntegerField()
    user = serializers.IntegerField(required=False)
    activity = serializers.IntegerField(required=False, allow_null=True)
    quantity = serializers.IntegerField(min_value=1, default=1)
    borrow_date = serializers.DateField(required=False)
    due_date = serializers.DateField()
    deposit = serializers.DecimalField(max_digits=8, decimal_places=2, default=0)