from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from fengyun.excel import build_xlsx
from fengyun.permissions import IsOfficerOrAbove, ReadOnlyOrOfficer

from activities.models import Activity

from .models import Gear, GearLoan
from .serializers import GearBorrowSerializer, GearLoanSerializer, GearSerializer

User = get_user_model()


class GearViewSet(viewsets.ModelViewSet):
    queryset = Gear.objects.all()
    serializer_class = GearSerializer
    permission_classes = [ReadOnlyOrOfficer]

    def get_queryset(self):
        qs = Gear.objects.all()
        params = self.request.query_params
        if cat := params.get("category"):
            qs = qs.filter(category=cat)
        if st := params.get("status"):
            qs = qs.filter(status=st)
        if kw := params.get("keyword"):
            qs = qs.filter(Q(name__icontains=kw) | Q(brand__icontains=kw))
        if params.get("available") in ("1", "true"):
            qs = qs.filter(quantity_available__gt=0, status="normal")
        return qs

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def summary(self, request):
        qs = Gear.objects.all()
        agg = qs.aggregate(
            kinds=Count("id"),
            total=Sum("quantity_total"),
            available=Sum("quantity_available"),
            value=Sum("unit_value"),
        )
        borrowed = GearLoan.objects.filter(status__in=("borrowed", "overdue")).count()
        overdue = GearLoan.objects.filter(status="borrowed",
                                           due_date__lt=timezone.localdate()).count()
        by_cat = list(qs.values("category").annotate(c=Sum("quantity_total")).order_by("-c"))
        return Response({**agg, "borrowed_orders": borrowed, "overdue_orders": overdue,
                         "by_category": by_cat})

    @action(detail=False, methods=["get"], permission_classes=[IsOfficerOrAbove])
    def export(self, request):
        qs = self.get_queryset()
        headers = ["装备名称", "类别", "品牌", "型号/规格", "总数", "可借", "存放位置",
                   "责任人", "状态", "单价", "备注"]
        rows = [
            [g.name, g.get_category_display(), g.brand, g.model, g.quantity_total,
             g.quantity_available, g.location, g.keeper, g.get_status_display(),
             float(g.unit_value), g.note]
            for g in qs
        ]
        stamp = timezone.localtime().strftime("%Y%m%d%H%M")
        return build_xlsx(headers, rows, f"峰云社装备台账-{stamp}.xlsx", "装备台账")


class GearLoanViewSet(viewsets.ModelViewSet):
    queryset = GearLoan.objects.select_related("gear", "user", "activity", "operator")
    serializer_class = GearLoanSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if not getattr(user, "is_officer", False):
            qs = qs.filter(user=user)
        params = self.request.query_params
        if st := params.get("status"):
            qs = qs.filter(status=st)
        if uid := params.get("user"):
            qs = qs.filter(user_id=uid)
        if params.get("overdue") in ("1", "true"):
            qs = qs.filter(status="borrowed", due_date__lt=timezone.localdate())
        return qs

    @action(detail=False, methods=["post"], permission_classes=[IsOfficerOrAbove])
    def borrow(self, request):
        s = GearBorrowSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data

        with transaction.atomic():
            gear = Gear.objects.select_for_update().filter(pk=data["gear"]).first()
            if not gear:
                return Response({"detail": "装备不存在"}, status=404)
            if gear.status != "normal":
                return Response({"detail": "该装备当前不可借出"}, status=400)

            qty = data["quantity"]
            if gear.quantity_available < qty:
                return Response(
                    {"detail": f"可借数量不足，当前仅剩 {gear.quantity_available} 件"},
                    status=400,
                )

            borrower = request.user
            if data.get("user"):
                borrower = User.objects.filter(pk=data["user"]).first()
                if not borrower:
                    return Response({"detail": "借用人不存在"}, status=400)

            activity_id = data.get("activity")
            if activity_id and not Activity.objects.filter(pk=activity_id).exists():
                return Response({"detail": "关联活动不存在"}, status=400)

            gear.quantity_available -= qty
            gear.save(update_fields=["quantity_available"])

            loan = GearLoan.objects.create(
                gear=gear,
                user=borrower,
                activity_id=activity_id or None,
                quantity=qty,
                borrow_date=data.get("borrow_date") or timezone.localdate(),
                due_date=data["due_date"],
                deposit=data.get("deposit", 0),
                operator=request.user,
            )

        return Response(GearLoanSerializer(loan).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[IsOfficerOrAbove])
    def give_back(self, request, pk=None):
        loan = self.get_object()
        if loan.status in ("returned", "damaged", "lost"):
            return Response(
                {"detail": f"该记录已是「{loan.get_status_display()}」，无需再次归还"},
                status=400,
            )

        damaged = request.data.get("damaged") in (True, "true", "1")
        note = request.data.get("damage_note", "")

        with transaction.atomic():
            raw_date = request.data.get("return_date")
            loan.return_date = parse_date(raw_date) if raw_date else timezone.localdate()
            loan.status = "damaged" if damaged else "returned"
            loan.damage_note = note
            loan.save(update_fields=["return_date", "status", "damage_note"])

            gear = Gear.objects.select_for_update().get(pk=loan.gear_id)
            if not damaged:
                gear.quantity_available = min(
                    gear.quantity_available + loan.quantity, gear.quantity_total
                )
                gear.save(update_fields=["quantity_available"])
            else:
                gear.quantity_total = max(gear.quantity_total - loan.quantity, 0)
                gear.save(update_fields=["quantity_total"])

        return Response(GearLoanSerializer(loan).data)

    @action(detail=False, methods=["get"], permission_classes=[IsOfficerOrAbove])
    def export(self, request):
        qs = self.get_queryset()
        headers = ["装备", "借用人", "学号", "关联活动", "数量", "借出日期",
                   "应还日期", "实际归还", "状态", "押金", "说明"]
        rows = [
            [
                l.gear.name, l.user.display_name, l.user.student_id or "",
                l.activity.title if l.activity else "", l.quantity,
                l.borrow_date.strftime("%Y-%m-%d"),
                l.due_date.strftime("%Y-%m-%d"),
                l.return_date.strftime("%Y-%m-%d") if l.return_date else "",
                l.get_status_display(), float(l.deposit), l.damage_note,
            ]
            for l in qs
        ]
        stamp = timezone.localtime().strftime("%Y%m%d%H%M")
        return build_xlsx(headers, rows, f"峰云社装备借还明细-{stamp}.xlsx", "借还明细")